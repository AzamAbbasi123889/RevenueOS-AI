from __future__ import annotations

import csv
import hashlib
import io
import json
import smtplib
import time
import uuid
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
from email.message import EmailMessage as SMTPMessage
from io import BytesIO
from pathlib import PurePosixPath
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .config import settings
from .graph import sync_graph
from .database import Base, SessionLocal, engine, get_db
from .models import (
    Activity, Approval, AuditLog, Campaign, Company, Contact, Deal, Document, EmailMessage,
    Lead, LeadScoreHistory, Meeting, Membership, Notification, Organization, ResearchRecord,
    Task, User, WorkflowExecution, Workspace, DocumentChunk,
)
from .security import create_access_token, current_context, hash_password, verify_password, require_roles
from .services.discovery import discover
from .services.commands import create_execution_and_approval
from .services.demo_seed import seed_demo
from .services.scoring import calculate_lead_score
from .ai.agents.catalog import get_agent_catalog
from .ai.providers.registry import ProviderRegistry

@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.demo_seed_on_start:
        with SessionLocal() as db:
            seed_demo(db)
    with SessionLocal() as db:
        sync_graph(db)
    yield


app = FastAPI(
    title="RevenueOS AI API", version="0.1.0",
    description="Revenue intelligence, CRM, approvals and automation API.",
    openapi_url="/api/v1/openapi.json", docs_url="/api/docs", redoc_url="/api/redoc",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)


@app.get("/", tags=["system"])
def root():
    return {"product": "RevenueOS AI", "tagline": "From discovery to closed deals.", "api": "/api/v1", "docs": "/api/docs"}


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "environment": settings.environment, "mode": "demo" if settings.demo_mode else "production"}


@app.get("/health/ready", tags=["system"])
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(select(func.count(Workspace.id)))
        return {"status": "ready", "database": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database not ready") from exc


class SignupBody(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=12, max_length=128)
    organization_name: str = Field(min_length=2, max_length=160)


class LoginBody(BaseModel):
    email: EmailStr
    password: str


class CommandBody(BaseModel):
    objective: str = Field(min_length=8, max_length=2000)


class ApprovalDecision(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
    action_hash: str = Field(min_length=16, max_length=64)
    note: str | None = Field(default=None, max_length=1000)


class LeadCreate(BaseModel):
    company_id: str
    contact_id: str | None = None
    status: str = "New Lead"
    source: str = "Manual"


class DealCreate(BaseModel):
    company_id: str
    lead_id: str | None = None
    name: str = Field(min_length=2, max_length=180)
    stage: str = "New Lead"
    amount: float = Field(ge=0)
    probability: float = Field(default=0.1, ge=0, le=1)
    expected_close_date: str | None = None


class TaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str = ""
    lead_id: str | None = None
    deal_id: str | None = None
    priority: str = "Medium"
    due_date: str | None = None


class CompanyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    domain: str = Field(min_length=3, max_length=255)
    website: str
    industry: str = "Other"
    country: str = "Unknown"
    city: str = "Unknown"
    description: str = ""
    technologies: list[str] = []


def _company_dict(c: Company) -> dict:
    return {
        "id": c.id, "name": c.name, "domain": c.domain, "website": c.website,
        "industry": c.industry, "country": c.country, "city": c.city,
        "employee_range": c.employee_range, "description": c.description,
        "technologies": c.technologies, "hiring_signals": c.hiring_signals,
        "source_urls": c.source_urls, "is_synthetic": c.is_synthetic,
        "last_researched_at": c.last_researched_at.isoformat() if c.last_researched_at else None,
        "created_at": c.created_at.isoformat(),
    }


def _lead_dict(db: Session, lead: Lead) -> dict:
    company = db.get(Company, lead.company_id)
    contact = db.get(Contact, lead.contact_id) if lead.contact_id else None
    return {
        "id": lead.id, "source_urls": company.source_urls if company else [], "company_id": lead.company_id, "company": company.name if company else None,
        "industry": company.industry if company else None, "country": company.country if company else None,
        "contact_id": lead.contact_id,
        "contact_name": f"{contact.first_name} {contact.last_name}" if contact else None,
        "email": contact.email if contact else None, "title": contact.title if contact else None,
        "status": lead.status, "source": lead.source, "score": lead.score,
        "score_category": lead.score_category, "score_factors": lead.score_factors,
        "score_confidence": lead.score_confidence, "next_action": lead.next_action,
        "is_synthetic": lead.is_synthetic, "created_at": lead.created_at.isoformat(),
    }


def _deal_dict(db: Session, deal: Deal) -> dict:
    company = db.get(Company, deal.company_id)
    return {
        "id": deal.id, "company_id": deal.company_id, "company": company.name if company else None,
        "lead_id": deal.lead_id, "name": deal.name, "stage": deal.stage,
        "amount": deal.amount, "probability": deal.probability,
        "weighted_amount": round(deal.amount * deal.probability, 2),
        "expected_close_date": deal.expected_close_date, "created_at": deal.created_at.isoformat(),
    }


def _record_activity(db: Session, workspace_id: str, actor_id: str | None, entity_type: str, entity_id: str, action: str, description: str, metadata: dict | None = None) -> None:
    db.add(Activity(workspace_id=workspace_id, actor_id=actor_id, entity_type=entity_type,
                    entity_id=entity_id, action=action, description=description, metadata_json=metadata or {}))


def _audit(db: Session, workspace_id: str, actor_id: str | None, action: str, resource_type: str, resource_id: str | None, details: dict | None = None) -> None:
    db.add(AuditLog(workspace_id=workspace_id, actor_id=actor_id, action=action,
                    resource_type=resource_type, resource_id=resource_id, details=details or {}))


def _approval_dict(a: Approval) -> dict:
    return {
        "id": a.id, "action_type": a.action_type, "title": a.title, "description": a.description,
        "proposed_action": a.proposed_action, "action_hash": a.action_hash, "status": a.status,
        "risk_level": a.risk_level, "estimated_cost": a.estimated_cost,
        "created_at": a.created_at.isoformat(), "decision_at": a.decision_at.isoformat() if a.decision_at else None,
    }


# ---------------------------- Authentication / workspaces ----------------------------
if not settings.local_demo:
    @app.post("/api/v1/auth/register", tags=["auth"])
    def register(body: SignupBody, db: Session = Depends(get_db)):
        if db.query(User).filter(func.lower(User.email) == body.email.lower()).first():
            raise HTTPException(status_code=409, detail="An account with this email already exists")
        org = Organization(name=body.organization_name)
        user = User(email=body.email.lower(), full_name=body.full_name, password_hash=hash_password(body.password))
        db.add_all([org, user]); db.flush()
        workspace = Workspace(organization_id=org.id, name=f"{body.organization_name} Workspace", is_demo=False)
        db.add(workspace); db.flush()
        membership = Membership(workspace_id=workspace.id, user_id=user.id, role="Owner")
        db.add(membership)
        _audit(db, workspace.id, user.id, "account.registered", "user", user.id)
        db.commit()
        token = create_access_token(user.id, workspace.id, "Owner")
        return {"access_token": token, "token_type": "bearer", "workspace_id": workspace.id,
                "user": {"id": user.id, "email": user.email, "full_name": user.full_name, "email_verified": user.email_verified}}


    @app.post("/api/v1/auth/login", tags=["auth"])
    def login(body: LoginBody, db: Session = Depends(get_db)):
        user = db.query(User).filter(func.lower(User.email) == body.email.lower()).first()
        if not user or not verify_password(body.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        if not user.is_active:
            raise HTTPException(status_code=403, detail="Account is disabled")
        membership = db.query(Membership).filter(Membership.user_id == user.id).first()
        if not membership:
            raise HTTPException(status_code=403, detail="No workspace membership found")
        workspace = db.get(Workspace, membership.workspace_id)
        token = create_access_token(user.id, workspace.id, membership.role)
        return {"access_token": token, "token_type": "bearer", "workspace_id": workspace.id,
                "user": {"id": user.id, "email": user.email, "full_name": user.full_name, "email_verified": user.email_verified}}


@app.get("/api/v1/workspace/profile", tags=["workspace"])
@app.get("/api/v1/auth/me", tags=["auth"])
def me(ctx: dict = Depends(current_context)):
    u = ctx["user"]
    return {"id": u.id, "email": u.email, "full_name": u.full_name, "role": ctx["role"],
            "workspace": {"id": ctx["workspace"].id, "name": ctx["workspace"].name, "is_demo": ctx["workspace"].is_demo}}


@app.get("/api/v1/workspaces", tags=["workspaces"])
def list_workspaces(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(Membership, Workspace).join(Workspace, Membership.workspace_id == Workspace.id).filter(Membership.user_id == ctx["user"].id).all()
    return [{"id": w.id, "name": w.name, "role": m.role, "is_demo": w.is_demo} for m, w in rows]


# ---------------------------- Dashboard and core CRM ----------------------------
@app.get("/api/v1/dashboard", tags=["dashboard"])
def dashboard(period: str = Query("30d", pattern="^(today|7d|30d|90d|all)$"), ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    wid = ctx["workspace"].id
    since = datetime.now(timezone.utc) - timedelta(days={"today": 1, "7d": 7, "30d": 30, "90d": 90, "all": 36500}[period])
    leads = db.query(Lead).filter(Lead.workspace_id == wid).all()
    companies = db.query(Company).filter(Company.workspace_id == wid).count()
    deals = db.query(Deal).filter(Deal.workspace_id == wid).all()
    emails = db.query(EmailMessage).filter(EmailMessage.workspace_id == wid).all()
    workflows = db.query(WorkflowExecution).filter(WorkflowExecution.workspace_id == wid).all()
    approvals = db.query(Approval).filter(Approval.workspace_id == wid, Approval.status == "Pending").count()
    won = [d for d in deals if d.stage == "Closed Won"]
    pipeline = sum(d.amount for d in deals if d.stage not in {"Closed Won", "Closed Lost"})
    replies = [e for e in emails if e.direction == "inbound"]
    positive = [e for e in replies if e.classification in {"Interested", "Meeting Request", "Pricing Request"}]
    return {
        "period": period,
        "metrics": {
            "total_leads": len(leads), "new_leads": db.query(Lead).filter(Lead.workspace_id == wid, Lead.created_at >= since).count(),
            "qualified_leads": sum(1 for l in leads if l.status in {"Qualified", "Contacted", "Replied", "Interested", "Meeting Scheduled", "Proposal Sent", "Negotiation"}),
            "companies_researched": companies,
            "emails_drafted": sum(1 for e in emails if e.status == "Draft"),
            "emails_sent": sum(1 for e in emails if e.status in {"Sent", "Sandbox queued"}),
            "replies_received": len(replies), "positive_replies": len(positive),
            "meetings_booked": db.query(Meeting).filter(Meeting.workspace_id == wid, Meeting.status == "Scheduled").count(),
            "active_deals": sum(1 for d in deals if d.stage not in {"Closed Won", "Closed Lost"}),
            "pipeline_value": round(pipeline, 2), "weighted_pipeline": round(sum(d.amount * d.probability for d in deals if d.stage not in {"Closed Won", "Closed Lost"}), 2),
            "revenue_won": round(sum(d.amount for d in won), 2),
            "pending_approvals": approvals, "workflow_success_rate": round((sum(1 for w in workflows if w.status == "Completed") / len(workflows) * 100), 1) if workflows else 0,
            "ai_cost_usd": round(sum(w.estimated_cost for w in workflows), 4),
            "ai_tokens": None,
        },
        "lead_stages": _group_counts(leads, "status"),
        "deal_stages": [{"stage": stage, "count": sum(1 for d in deals if d.stage == stage), "value": round(sum(d.amount for d in deals if d.stage == stage), 2)} for stage in sorted({d.stage for d in deals})],
        "lead_score_buckets": [{"bucket": label, "count": sum(1 for l in leads if predicate(l.score))} for label, predicate in [
            ("85–100", lambda s: s >= 85), ("70–84", lambda s: 70 <= s < 85), ("50–69", lambda s: 50 <= s < 70), ("30–49", lambda s: 30 <= s < 50), ("0–29", lambda s: s < 30)]],
        "activity": _recent_activity(db, wid, 10),
        "data_mode": "synthetic demo data" if ctx["workspace"].is_demo else "workspace records",
    }


def _group_counts(rows: list, attr: str) -> list[dict]:
    grouped: dict[str, int] = {}
    for row in rows:
        value = getattr(row, attr)
        grouped[value] = grouped.get(value, 0) + 1
    return [{"name": k, "count": v} for k, v in sorted(grouped.items())]


def _recent_activity(db: Session, wid: str, limit: int) -> list[dict]:
    rows = db.query(Activity).filter(Activity.workspace_id == wid).order_by(Activity.created_at.desc()).limit(limit).all()
    return [{"id": a.id, "action": a.action, "description": a.description, "entity_type": a.entity_type, "entity_id": a.entity_id, "created_at": a.created_at.isoformat()} for a in rows]


@app.get("/api/v1/activity", tags=["activity"])
def activity(limit: int = Query(50, ge=1, le=200), ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    return _recent_activity(db, ctx["workspace"].id, limit)


@app.get("/api/v1/companies", tags=["companies"])
def companies(q: str | None = None, country: str | None = None, industry: str | None = None,
             limit: int = Query(50, ge=1, le=250), offset: int = Query(0, ge=0),
             ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    query = db.query(Company).filter(Company.workspace_id == ctx["workspace"].id)
    if q: query = query.filter(or_(Company.name.ilike(f"%{q}%"), Company.domain.ilike(f"%{q}%"), Company.description.ilike(f"%{q}%")))
    if country: query = query.filter(Company.country.ilike(f"%{country}%"))
    if industry: query = query.filter(Company.industry.ilike(f"%{industry}%"))
    total = query.count()
    rows = query.order_by(Company.name).offset(offset).limit(limit).all()
    return {"items": [_company_dict(c) for c in rows], "total": total, "limit": limit, "offset": offset}


@app.post("/api/v1/companies", tags=["companies"])
def create_company(body: CompanyCreate, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Sales Representative")) , db: Session = Depends(get_db)):
    domain = body.domain.lower().replace("https://", "").replace("http://", "").strip("/")
    if db.query(Company).filter(Company.workspace_id == ctx["workspace"].id, Company.domain == domain).first():
        raise HTTPException(status_code=409, detail="Company domain already exists in this workspace")
    company = Company(workspace_id=ctx["workspace"].id, **body.model_dump(exclude={"domain"}), domain=domain)
    db.add(company); db.flush()
    _record_activity(db, ctx["workspace"].id, ctx["user"].id, "company", company.id, "created", f"Created company {company.name}")
    _audit(db, ctx["workspace"].id, ctx["user"].id, "company.created", "company", company.id)
    db.commit(); db.refresh(company)
    return _company_dict(company)


@app.get("/api/v1/companies/{company_id}", tags=["companies"])
def company_detail(company_id: str, ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    company = db.query(Company).filter(Company.id == company_id, Company.workspace_id == ctx["workspace"].id).first()
    if not company: raise HTTPException(status_code=404, detail="Company not found")
    history = db.query(ResearchRecord).filter(ResearchRecord.workspace_id == ctx["workspace"].id, ResearchRecord.company_id == company_id).order_by(ResearchRecord.created_at.desc()).limit(10).all()
    return {**_company_dict(company), "research_history": [{"id": x.id, "summary": x.summary, "verified_facts": x.verified_facts, "hypotheses": x.hypotheses, "source_urls": x.source_urls, "confidence": x.confidence, "created_at": x.created_at.isoformat()} for x in history]}


@app.get("/api/v1/leads", tags=["leads"])
def leads(q: str | None = None, status_filter: str | None = None, min_score: int | None = Query(None, ge=0, le=100),
          limit: int = Query(50, ge=1, le=250), offset: int = Query(0, ge=0),
          ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    query = db.query(Lead).filter(Lead.workspace_id == ctx["workspace"].id)
    if status_filter: query = query.filter(Lead.status == status_filter)
    if min_score is not None: query = query.filter(Lead.score >= min_score)
    if q:
        query = query.join(Company, Lead.company_id == Company.id).outerjoin(Contact, Lead.contact_id == Contact.id).filter(or_(Company.name.ilike(f"%{q}%"), Contact.email.ilike(f"%{q}%"), Contact.first_name.ilike(f"%{q}%")))
    total = query.count()
    rows = query.order_by(Lead.score.desc(), Lead.created_at.desc()).offset(offset).limit(limit).all()
    return {"items": [_lead_dict(db, l) for l in rows], "total": total, "limit": limit, "offset": offset}


@app.post("/api/v1/leads", tags=["leads"])
def create_lead(body: LeadCreate, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Sales Representative")) , db: Session = Depends(get_db)):
    wid = ctx["workspace"].id
    company = db.query(Company).filter(Company.id == body.company_id, Company.workspace_id == wid).first()
    if not company: raise HTTPException(status_code=404, detail="Company not found in this workspace")
    contact = db.query(Contact).filter(Contact.id == body.contact_id, Contact.workspace_id == wid).first() if body.contact_id else None
    if body.contact_id and not contact: raise HTTPException(status_code=404, detail="Contact not found in this workspace")
    if contact and contact.company_id != company.id: raise HTTPException(status_code=422, detail="Contact does not belong to selected company")
    existing = db.query(Lead).filter(Lead.workspace_id == wid, Lead.contact_id == body.contact_id).first() if body.contact_id else None
    if existing: raise HTTPException(status_code=409, detail="Lead already exists for this contact")
    score = calculate_lead_score(company, contact)
    lead = Lead(workspace_id=wid, company_id=company.id, contact_id=body.contact_id, status=body.status,
                source=body.source, score=score["score"], score_category=score["category"], score_factors=score["factors"],
                score_confidence=score["confidence"], next_action=score["next_action"])
    db.add(lead); db.flush()
    _record_activity(db, wid, ctx["user"].id, "lead", lead.id, "created", f"Created lead for {company.name}")
    db.commit(); db.refresh(lead)
    return _lead_dict(db, lead)


@app.get("/api/v1/leads/{lead_id}", tags=["leads"])
def lead_detail(lead_id: str, ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.workspace_id == ctx["workspace"].id).first()
    if not lead: raise HTTPException(status_code=404, detail="Lead not found")
    return _lead_dict(db, lead)


@app.post("/api/v1/leads/{lead_id}/rescore", tags=["leads"])
def rescore_lead(lead_id: str, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Sales Representative")) , db: Session = Depends(get_db)):
    wid = ctx["workspace"].id
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.workspace_id == wid).first()
    if not lead: raise HTTPException(status_code=404, detail="Lead not found")
    company = db.get(Company, lead.company_id); contact = db.get(Contact, lead.contact_id) if lead.contact_id else None
    result = calculate_lead_score(company, contact)
    db.add(LeadScoreHistory(workspace_id=wid, lead_id=lead.id, previous_score=lead.score, new_score=result["score"], factors=result["factors"], reason="Manual rescore"))
    lead.score = result["score"]; lead.score_category = result["category"]; lead.score_factors = result["factors"]
    lead.score_confidence = result["confidence"]; lead.next_action = result["next_action"]
    _record_activity(db, wid, ctx["user"].id, "lead", lead.id, "rescored", f"Lead rescored to {lead.score}")
    db.commit(); db.refresh(lead)
    return _lead_dict(db, lead)


@app.get("/api/v1/leads/{lead_id}/score-history", tags=["leads"])
def lead_score_history(lead_id: str, ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.workspace_id == ctx["workspace"].id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    rows = db.query(LeadScoreHistory).filter(
        LeadScoreHistory.workspace_id == ctx["workspace"].id,
        LeadScoreHistory.lead_id == lead_id,
    ).order_by(LeadScoreHistory.created_at.desc()).limit(100).all()
    return {"items": [{"id": row.id, "previous_score": row.previous_score, "new_score": row.new_score,
                       "factors": row.factors, "reason": row.reason, "created_at": row.created_at.isoformat()}
                      for row in rows], "total": len(rows)}


@app.patch("/api/v1/leads/{lead_id}/status", tags=["leads"])
def update_lead_status(lead_id: str, status: str, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Sales Representative")) , db: Session = Depends(get_db)):
    allowed = {"New Lead", "Researching", "Qualified", "Contacted", "Replied", "Interested", "Meeting Scheduled", "Proposal Sent", "Negotiation", "Closed Won", "Closed Lost"}
    if status not in allowed: raise HTTPException(status_code=422, detail="Unsupported CRM stage")
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.workspace_id == ctx["workspace"].id).first()
    if not lead: raise HTTPException(status_code=404, detail="Lead not found")
    previous = lead.status; lead.status = status
    _record_activity(db, ctx["workspace"].id, ctx["user"].id, "lead", lead.id, "stage_changed", f"Lead moved from {previous} to {status}", {"from": previous, "to": status})
    db.commit(); db.refresh(lead)
    return _lead_dict(db, lead)


@app.get("/api/v1/deals", tags=["deals"])
def deals(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(Deal).filter(Deal.workspace_id == ctx["workspace"].id).order_by(Deal.updated_at.desc()).all()
    return {"items": [_deal_dict(db, d) for d in rows], "total": len(rows)}


@app.post("/api/v1/deals", tags=["deals"])
def create_deal(body: DealCreate, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Sales Representative")) , db: Session = Depends(get_db)):
    wid = ctx["workspace"].id
    company = db.query(Company).filter(Company.id == body.company_id, Company.workspace_id == wid).first()
    if not company: raise HTTPException(status_code=404, detail="Company not found")
    if body.lead_id:
        linked_lead = db.query(Lead).filter(Lead.id == body.lead_id, Lead.workspace_id == wid).first()
        if not linked_lead or linked_lead.company_id != company.id:
            raise HTTPException(status_code=422, detail="Lead must belong to the selected company and workspace")
    deal = Deal(workspace_id=wid, **body.model_dump()); db.add(deal); db.flush()
    _record_activity(db, wid, ctx["user"].id, "deal", deal.id, "created", f"Created deal {deal.name}")
    db.commit(); db.refresh(deal)
    return _deal_dict(db, deal)


@app.patch("/api/v1/deals/{deal_id}/stage", tags=["deals"])
def move_deal(deal_id: str, stage: str, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager")) , db: Session = Depends(get_db)):
    allowed = {"New Lead", "Researching", "Qualified", "Contacted", "Replied", "Interested", "Meeting Scheduled", "Proposal Sent", "Negotiation", "Closed Won", "Closed Lost"}
    if stage not in allowed: raise HTTPException(status_code=422, detail="Unsupported CRM stage")
    deal = db.query(Deal).filter(Deal.id == deal_id, Deal.workspace_id == ctx["workspace"].id).first()
    if not deal: raise HTTPException(status_code=404, detail="Deal not found")
    previous = deal.stage; deal.stage = stage
    if stage == "Closed Won": deal.probability = 1.0
    if stage == "Closed Lost": deal.probability = 0.0
    _record_activity(db, ctx["workspace"].id, ctx["user"].id, "deal", deal.id, "stage_changed", f"Deal moved from {previous} to {stage}", {"from": previous, "to": stage})
    db.commit(); db.refresh(deal)
    return _deal_dict(db, deal)


@app.get("/api/v1/tasks", tags=["tasks"])
def tasks(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(Task).filter(Task.workspace_id == ctx["workspace"].id).order_by(Task.created_at.desc()).all()
    return [{"id": t.id, "title": t.title, "description": t.description, "status": t.status, "priority": t.priority,
             "due_date": t.due_date, "lead_id": t.lead_id, "deal_id": t.deal_id} for t in rows]


@app.post("/api/v1/tasks", tags=["tasks"])
def create_task(body: TaskCreate, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Sales Representative")) , db: Session = Depends(get_db)):
    wid = ctx["workspace"].id
    if body.lead_id and not db.query(Lead).filter(Lead.id == body.lead_id, Lead.workspace_id == wid).first(): raise HTTPException(status_code=404, detail="Lead not found")
    if body.deal_id and not db.query(Deal).filter(Deal.id == body.deal_id, Deal.workspace_id == wid).first(): raise HTTPException(status_code=404, detail="Deal not found")
    task = Task(workspace_id=wid, **body.model_dump(), owner_id=ctx["user"].id); db.add(task); db.flush()
    _record_activity(db, wid, ctx["user"].id, "task", task.id, "created", f"Created task {task.title}")
    db.commit(); db.refresh(task)
    return {"id": task.id, "title": task.title, "status": task.status, "priority": task.priority, "due_date": task.due_date}


# ---------------------------- AI Command Center and approvals ----------------------------
@app.post("/api/v1/commands", tags=["ai"])
def submit_command(body: CommandBody, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Sales Representative", "Analyst")) , db: Session = Depends(get_db)):
    execution, approval = create_execution_and_approval(db, ctx["workspace"].id, ctx["user"].id, body.objective)
    _audit(db, ctx["workspace"].id, ctx["user"].id, "ai.command.created", "workflow_execution", execution.id, {"objective": body.objective})
    db.commit()
    return {"execution": {"id": execution.id, "workflow_key": execution.workflow_key, "status": execution.status,
                           "plan": execution.output_json["plan"]}, "approval": _approval_dict(approval),
            "message": "Plan created. Research will begin only after approval."}


@app.get("/api/v1/approvals", tags=["approvals"])
def approvals(status_filter: str | None = "Pending", ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    query = db.query(Approval).filter(Approval.workspace_id == ctx["workspace"].id)
    if status_filter: query = query.filter(Approval.status == status_filter)
    rows = query.order_by(Approval.created_at.desc()).all()
    return {"items": [_approval_dict(a) for a in rows], "total": len(rows)}


def _run_research_approval(db: Session, ctx: dict, approval: Approval) -> dict:
    action = approval.proposed_action
    execution = db.query(WorkflowExecution).filter(WorkflowExecution.id == action.get("execution_id"), WorkflowExecution.workspace_id == ctx["workspace"].id).first()
    if not execution: raise HTTPException(status_code=404, detail="Associated execution was not found")
    plan = action["plan"]; wid = ctx["workspace"].id
    if action.get("operation") == "live_search":
        companies_found = discover(db, wid, plan)
    else:
        query = db.query(Company).filter(Company.workspace_id == wid)
        if plan.get("country"): query = query.filter(Company.country.ilike(f"%{plan['country']}%"))
        if plan.get("industry") and plan["industry"].lower() not in {"software", "saas"}:
            query = query.filter(Company.industry.ilike(f"%{plan['industry']}%"))
        companies_found = query.order_by(Company.name).limit(plan["limit"]).all()
    created_ids = []
    research_created = 0
    rescored = 0
    for company in companies_found:
        contact = db.query(Contact).filter(Contact.workspace_id == wid, Contact.company_id == company.id).order_by(Contact.created_at).first()
        score = calculate_lead_score(company, contact)
        lead = db.query(Lead).filter(Lead.workspace_id == wid, Lead.company_id == company.id).first()
        if not lead:
            lead = Lead(workspace_id=wid, company_id=company.id, contact_id=contact.id if contact else None,
                        source="AI Command Center", score=score["score"], score_category=score["category"],
                        score_factors=score["factors"], score_confidence=score["confidence"], next_action=score["next_action"],
                        is_synthetic=company.is_synthetic)
            db.add(lead); db.flush()
            _record_activity(db, wid, ctx["user"].id, "lead", lead.id, "discovered", f"Lead discovered from command for {company.name}")
        else:
            db.add(LeadScoreHistory(workspace_id=wid, lead_id=lead.id, previous_score=lead.score,
                                    new_score=score["score"], factors=score["factors"], reason="Command Center qualification"))
            if contact and not lead.contact_id:
                lead.contact_id = contact.id
            lead.score = score["score"]
            lead.score_category = score["category"]
            lead.score_factors = score["factors"]
            lead.score_confidence = score["confidence"]
            lead.next_action = score["next_action"]
            rescored += 1
        # Demo/local research stores verified data fields separately from hypotheses.
        # External web claims are not implied by this seeded-record operation.
        facts = [
            {"field": "industry", "value": company.industry, "source_url": company.source_urls[0] if company.source_urls else None},
            {"field": "country", "value": company.country, "source_url": company.source_urls[0] if company.source_urls else None},
            {"field": "technologies", "value": company.technologies, "source_url": company.source_urls[0] if company.source_urls else None},
            {"field": "hiring_signals", "value": company.hiring_signals, "source_url": company.source_urls[0] if company.source_urls else None},
        ]
        hypotheses = [{"statement": "Potential workflow automation fit based on company profile.",
                       "evidence_basis": ["industry", "technologies", "hiring_signals"], "confidence": 0.35,
                       "classification": "hypothesis"}]
        db.add(ResearchRecord(workspace_id=wid, company_id=company.id,
                              summary=company.description or "No company summary available.",
                              verified_facts=facts, hypotheses=hypotheses,
                              source_urls=company.source_urls, confidence=0.65 if company.source_urls else 0.25))
        company.last_researched_at = datetime.now(timezone.utc)
        research_created += 1
        created_ids.append(lead.id)
    execution.status = "Completed"
    execution.output_json = {"companies_found": len(companies_found), "lead_ids": created_ids,
                             "research_records_created": research_created, "existing_leads_rescored": rescored,
                             "synthetic_records": sum(1 for c in companies_found if c.is_synthetic), "plan": plan}
    execution.ended_at = datetime.now(timezone.utc)
    approval.status = "Approved"
    return execution.output_json


def _run_email_approval(db: Session, ctx: dict, approval: Approval) -> dict:
    action = approval.proposed_action
    message = db.query(EmailMessage).filter(EmailMessage.id == action.get("email_message_id"), EmailMessage.workspace_id == ctx["workspace"].id).first()
    if not message: raise HTTPException(status_code=404, detail="Email draft not found")
    if message.status not in {"Draft", "Approved"}: raise HTTPException(status_code=409, detail="Email is no longer eligible for delivery")
    if settings.smtp_enabled:
        if settings.demo_mode and settings.smtp_host not in {"mailpit", "localhost", "127.0.0.1"}:
            raise HTTPException(status_code=403, detail="Demo mode only permits delivery through a local SMTP sandbox")
        if not settings.demo_mode and ctx["workspace"].is_demo:
            raise HTTPException(status_code=403, detail="Demo workspace cannot send external email")
        smtp_msg = SMTPMessage(); smtp_msg["From"] = "revenueos-demo@localhost"
        smtp_msg["To"] = message.recipient; smtp_msg["Subject"] = message.subject; smtp_msg.set_content(message.body)
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=8) as smtp:
                smtp.send_message(smtp_msg)
            message.status = "Sent"; message.sent_at = datetime.now(timezone.utc)
            delivery = "Mailpit sandbox" if settings.demo_mode else "configured SMTP"
        except (OSError, smtplib.SMTPException) as exc:
            raise HTTPException(status_code=502, detail=f"Configured SMTP delivery failed: {type(exc).__name__}") from exc
    else:
        message.status = "Approved"
        delivery = "approved draft; SMTP is not enabled"
    approval.status = "Approved"
    return {"email_message_id": message.id, "status": message.status, "delivery": delivery}


@app.post("/api/v1/approvals/{approval_id}/decision", tags=["approvals"])
def decide_approval(approval_id: str, body: ApprovalDecision, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager")) , db: Session = Depends(get_db)):
    approval = db.query(Approval).filter(Approval.id == approval_id, Approval.workspace_id == ctx["workspace"].id).first()
    if not approval: raise HTTPException(status_code=404, detail="Approval not found")
    if approval.status != "Pending": raise HTTPException(status_code=409, detail="Approval has already been decided")
    if body.action_hash != approval.action_hash: raise HTTPException(status_code=409, detail="Approval no longer matches the proposed action")
    approval.decision_by = ctx["user"].id; approval.decision_at = datetime.now(timezone.utc); approval.decision_note = body.note
    result = {"status": "Rejected"}
    if body.decision == "reject":
        approval.status = "Rejected"
        if approval.action_type == "research_execution":
            execution = db.get(WorkflowExecution, approval.proposed_action.get("execution_id"))
            if execution and execution.workspace_id == ctx["workspace"].id:
                execution.status = "Cancelled"; execution.ended_at = datetime.now(timezone.utc)
    else:
        if approval.action_type == "research_execution": result = _run_research_approval(db, ctx, approval)
        elif approval.action_type == "email_send" and approval.proposed_action.get("demo") is True:
            result = {"demo_recorded": True, "external_action_performed": False, "note": "Synthetic sample approval only; no email was sent."}
        elif approval.action_type == "email_send": result = _run_email_approval(db, ctx, approval)
        else: raise HTTPException(status_code=422, detail="Unsupported approval action")
        approval.status = "Approved"
    _audit(db, ctx["workspace"].id, ctx["user"].id, f"approval.{approval.status.lower()}", "approval", approval.id, {"action_hash": approval.action_hash})
    db.commit()
    if approval.action_type == "research_execution" and approval.status == "Approved":
        sync_graph(db)
    return {"approval": _approval_dict(approval), "result": result}


@app.post("/api/v1/leads/{lead_id}/draft-email", tags=["campaigns"])
def draft_email(lead_id: str, ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Sales Representative")) , db: Session = Depends(get_db)):
    wid = ctx["workspace"].id
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.workspace_id == wid).first()
    if not lead: raise HTTPException(status_code=404, detail="Lead not found")
    contact = db.get(Contact, lead.contact_id) if lead.contact_id else None
    company = db.get(Company, lead.company_id)
    if not contact or not contact.email: raise HTTPException(status_code=422, detail="Lead has no contact email; enrichment is required")
    evidence = company.description or f"{company.industry} company based in {company.country}"
    subject = f"A possible workflow improvement for {company.name}"
    body = (f"Hi {contact.first_name},\n\nI came across {company.name} and noticed your work in {company.industry.lower()}. "
            f"Based on the company information available to us ({evidence[:220]}), there may be an opportunity to simplify "
            "one or two repetitive operations with practical AI automation.\n\nWould a short conversation next week be useful?\n\nBest,\nRevenueOS Team\n\n"
            "Note: This message is a draft generated for review. Please verify every claim before sending.")
    key = f"lead:{lead.id}:first-touch:v1"
    existing = db.query(EmailMessage).filter(EmailMessage.idempotency_key == key).first()
    if existing:
        message = existing
    else:
        message = EmailMessage(workspace_id=wid, lead_id=lead.id, direction="outbound", recipient=contact.email,
                               subject=subject, body=body, status="Draft", idempotency_key=key)
        db.add(message); db.flush()
    proposed = {"email_message_id": message.id, "recipient": message.recipient, "subject": message.subject,
                "body_sha256": hashlib.sha256(message.body.encode()).hexdigest()}
    digest = hashlib.sha256(json.dumps(proposed, sort_keys=True).encode()).hexdigest()
    approval = db.query(Approval).filter(Approval.workspace_id == wid, Approval.action_hash == digest, Approval.status == "Pending").first()
    if not approval:
        approval = Approval(workspace_id=wid, requested_by=ctx["user"].id, action_type="email_send",
                            title=f"Review email to {contact.email}", description="Quality review: draft references stored company information; human verification is required.",
                            proposed_action=proposed, action_hash=digest, risk_level="Medium", estimated_cost=0.0)
        db.add(approval)
    _record_activity(db, wid, ctx["user"].id, "email", message.id, "drafted", f"Draft prepared for {company.name}")
    db.commit(); db.refresh(message); db.refresh(approval)
    return {"email": {"id": message.id, "recipient": message.recipient, "subject": message.subject, "body": message.body, "status": message.status}, "approval": _approval_dict(approval)}


@app.post("/api/v1/demo/replies/{lead_id}", tags=["demo"])
def simulate_reply(lead_id: str, body: dict[str, Any], ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager")) , db: Session = Depends(get_db)):
    if not ctx["workspace"].is_demo: raise HTTPException(status_code=403, detail="Reply simulation is available only in demo mode")
    wid = ctx["workspace"].id
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.workspace_id == wid).first()
    if not lead: raise HTTPException(status_code=404, detail="Lead not found")
    contact = db.get(Contact, lead.contact_id) if lead.contact_id else None
    text = str(body.get("body", "Thanks, interested. Please send some details."))[:10000]
    lowered = text.lower()
    if any(k in lowered for k in ["unsubscribe", "remove me", "stop emailing"]): classification = "Unsubscribe"
    elif any(k in lowered for k in ["meeting", "calendar", "book a call", "availability"]): classification = "Meeting Request"
    elif any(k in lowered for k in ["price", "pricing", "cost", "quote"]): classification = "Pricing Request"
    elif any(k in lowered for k in ["not interested", "no thanks", "not relevant"]): classification = "Not Interested"
    elif any(k in lowered for k in ["later", "next month", "follow up"]): classification = "Follow Up Later"
    elif any(k in lowered for k in ["interested", "tell me more", "sounds good", "details"]): classification = "Interested"
    else: classification = "Unknown"
    recipient = contact.email if contact else "unknown@example.com"
    idem = f"simulated-reply:{lead.id}:{hashlib.sha256(text.encode()).hexdigest()[:16]}"
    existing = db.query(EmailMessage).filter(EmailMessage.idempotency_key == idem).first()
    duplicate = existing is not None
    follow_up_created = False
    execution_id = None
    if not duplicate:
        db.add(EmailMessage(workspace_id=wid, lead_id=lead.id, direction="inbound", recipient=recipient,
                            subject=f"Re: Conversation with {recipient}", body=text, status="Received",
                            idempotency_key=idem, classification=classification))
        if classification == "Unsubscribe":
            lead.status = "Closed Lost"
            _record_activity(db, wid, ctx["user"].id, "lead", lead.id, "suppressed", "Lead opted out; scheduled outreach must stop")
        elif classification in {"Interested", "Meeting Request", "Pricing Request"}:
            lead.status = "Interested" if classification == "Interested" else "Replied"
            task_title = "Schedule discovery meeting" if classification == "Meeting Request" else "Respond to pricing request" if classification == "Pricing Request" else "Follow up with interested prospect"
            db.add(Task(workspace_id=wid, lead_id=lead.id, title=task_title, priority="High", owner_id=ctx["user"].id))
            follow_up_created = True
        elif classification == "Follow Up Later":
            db.add(Task(workspace_id=wid, lead_id=lead.id, title="Follow up later as requested", priority="Medium", owner_id=ctx["user"].id))
            follow_up_created = True
        _record_activity(db, wid, ctx["user"].id, "lead", lead.id, "reply_classified", f"Reply classified as {classification}", {"classification": classification})
        execution = WorkflowExecution(workspace_id=wid, workflow_key="ai-reply-classification", workflow_name="AI Reply Classification", status="Completed", trigger_source="demo-inbox", input_json={"lead_id": lead.id, "idempotency_key": idem}, output_json={"classification": classification})
        db.add(execution)
        db.flush()
        execution_id = execution.id
    db.commit()
    return {"classification": classification, "lead": _lead_dict(db, lead), "workflow_execution_id": execution_id,
            "duplicate": duplicate, "follow_up_created": follow_up_created}


@app.post("/api/v1/demo/meetings", tags=["demo"])
def create_demo_meeting(body: dict[str, Any], ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Sales Representative")) , db: Session = Depends(get_db)):
    if not ctx["workspace"].is_demo: raise HTTPException(status_code=403, detail="Sandbox meetings are demo-only")
    lead_id = body.get("lead_id")
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.workspace_id == ctx["workspace"].id).first() if lead_id else None
    if lead_id and not lead: raise HTTPException(status_code=404, detail="Lead not found")
    starts = datetime.now(timezone.utc) + timedelta(days=1)
    meeting = Meeting(workspace_id=ctx["workspace"].id, lead_id=lead.id if lead else None,
                      title=str(body.get("title", "RevenueOS demo discovery meeting"))[:180],
                      starts_at=starts, ends_at=starts + timedelta(minutes=30), provider="local-sandbox")
    db.add(meeting)
    db.flush()
    if lead: lead.status = "Meeting Scheduled"
    _record_activity(db, ctx["workspace"].id, ctx["user"].id, "meeting", meeting.id, "scheduled", "Local sandbox meeting created")
    db.commit(); db.refresh(meeting)
    return {"id": meeting.id, "title": meeting.title, "starts_at": meeting.starts_at.isoformat(), "ends_at": meeting.ends_at.isoformat(), "provider": meeting.provider, "status": meeting.status}


# ---------------------------- Workflow monitor / n8n callbacks ----------------------------
@app.get("/api/v1/workflow-executions", tags=["workflows"])
def workflow_executions(status_filter: str | None = None, limit: int = Query(100, ge=1, le=500), ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    query = db.query(WorkflowExecution).filter(WorkflowExecution.workspace_id == ctx["workspace"].id)
    if status_filter: query = query.filter(WorkflowExecution.status == status_filter)
    rows = query.order_by(WorkflowExecution.created_at.desc()).limit(limit).all()
    return {"items": [{"id": x.id, "workflow_key": x.workflow_key, "workflow_name": x.workflow_name,
                       "external_execution_id": x.external_execution_id, "status": x.status, "trigger_source": x.trigger_source,
                       "input": x.input_json, "output": x.output_json, "error": x.error_message,
                       "retry_count": x.retry_count, "duration_ms": x.duration_ms, "estimated_cost": x.estimated_cost,
                       "started_at": x.started_at.isoformat() if x.started_at else None,
                       "ended_at": x.ended_at.isoformat() if x.ended_at else None, "created_at": x.created_at.isoformat()} for x in rows], "total": len(rows)}


@app.get("/api/v1/workflow-executions/{execution_id}", tags=["workflows"])
def workflow_execution_detail(execution_id: str, ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    x = db.query(WorkflowExecution).filter(WorkflowExecution.id == execution_id, WorkflowExecution.workspace_id == ctx["workspace"].id).first()
    if not x: raise HTTPException(status_code=404, detail="Workflow execution not found")
    return {"id": x.id, "workflow_key": x.workflow_key, "workflow_name": x.workflow_name, "status": x.status,
            "input": x.input_json, "output": x.output_json, "error": x.error_message, "created_at": x.created_at.isoformat()}


@app.post("/api/v1/automation-events/{workflow_key}", tags=["automation"])
def automation_callback(workflow_key: str, payload: dict[str, Any], x_automation_key: str | None = Header(default=None), db: Session = Depends(get_db)):
    if not x_automation_key or x_automation_key != settings.automation_key:
        raise HTTPException(status_code=401, detail="Invalid automation credential")
    known_workflows = {
        "ai-command-orchestrator", "company-discovery", "company-website-research", "contact-enrichment",
        "email-verification", "lead-qualification", "business-pain-point-detection", "personalized-email-generation",
        "human-approval", "email-delivery", "follow-up-scheduler", "incoming-email-processing",
        "ai-reply-classification", "meeting-scheduling", "crm-synchronization", "duplicate-detection",
        "daily-sales-report", "slack-telegram-notifications", "knowledge-base-ingestion",
        "ai-memory-management", "api-cost-monitoring", "centralized-error-handling",
        "scheduled-company-reresearch", "lead-import-cleanup", "deal-stage-automation",
    }
    if workflow_key not in known_workflows:
        raise HTTPException(status_code=404, detail="Unknown workflow key")
    workspace_id = payload.get("workspace_id")
    if not settings.demo_mode and not workspace_id:
        raise HTTPException(status_code=422, detail="workspace_id is required outside demo mode")
    workspace = db.get(Workspace, workspace_id) if workspace_id else db.query(Workspace).filter(Workspace.is_demo.is_(True)).first()
    if not workspace: raise HTTPException(status_code=404, detail="Workspace not found")
    name = workflow_key.replace("-", " ").replace("_", " ").title()
    ext_id = str(payload.get("execution_id")) if payload.get("execution_id") else None
    existing = db.query(WorkflowExecution).filter(WorkflowExecution.external_execution_id == ext_id, WorkflowExecution.workspace_id == workspace.id).first() if ext_id else None
    if existing:
        return {"id": existing.id, "status": existing.status, "deduplicated": True}
    start = datetime.now(timezone.utc)
    execution = WorkflowExecution(workspace_id=workspace.id, workflow_key=workflow_key, workflow_name=name,
                                  external_execution_id=ext_id, status="Completed", trigger_source="n8n",
                                  input_json={k: v for k, v in payload.items() if k not in {"secret", "token", "password"}},
                                  output_json={"callback_received": True, "business_action_executed": False,
                                               "note": "Execution callback recorded. Provider-side completion is not inferred from this receipt."},
                                  started_at=start, ended_at=start)
    db.add(execution)
    db.flush()
    _record_activity(db, workspace.id, None, "workflow", execution.id, "callback_received", f"n8n callback received for {name}")
    db.commit(); db.refresh(execution)
    return {"id": execution.id, "status": execution.status, "deduplicated": False}


@app.get("/api/v1/workflow-executions/{execution_id}/events", tags=["workflows"])
def workflow_events(execution_id: str, ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    item = db.query(WorkflowExecution).filter(WorkflowExecution.id == execution_id, WorkflowExecution.workspace_id == ctx["workspace"].id).first()
    if not item: raise HTTPException(status_code=404, detail="Workflow execution not found")
    def stream():
        yield f"event: status\ndata: {json.dumps({'id': item.id, 'status': item.status, 'output': item.output_json})}\n\n"
        yield "event: complete\ndata: {}\n\n"
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ---------------------------- Knowledge / documents / exports ----------------------------
@app.post("/api/v1/documents", tags=["knowledge"])
def upload_document(file: UploadFile = File(...), ctx: dict = Depends(require_roles("Owner", "Administrator", "Sales Manager", "Analyst")), db: Session = Depends(get_db)):
    allowed = {".txt", ".md", ".csv", ".pdf", ".docx"}
    suffix = PurePosixPath(file.filename or "").suffix.lower()
    if suffix not in allowed:
        raise HTTPException(status_code=415, detail="Supported formats: PDF, DOCX, TXT, Markdown and CSV")
    raw = file.file.read(5_000_001)
    if len(raw) > 5_000_000:
        raise HTTPException(status_code=413, detail="File exceeds 5 MB limit")
    try:
        if suffix == ".pdf":
            if not raw.startswith(b"%PDF"):
                raise HTTPException(status_code=422, detail="File does not have a valid PDF signature")
            import fitz
            pdf = fitz.open(stream=raw, filetype="pdf")
            if pdf.page_count > 100:
                raise HTTPException(status_code=413, detail="PDF exceeds the 100-page ingestion limit")
            content = "\n\n".join(page.get_text("text") for page in pdf)
            pdf.close()
        elif suffix == ".docx":
            if not raw.startswith(b"PK"):
                raise HTTPException(status_code=422, detail="File does not have a valid DOCX container")
            from docx import Document as DocxDocument
            docx = DocxDocument(BytesIO(raw))
            content = "\n\n".join(p.text for p in docx.paragraphs if p.text.strip())
            for table in docx.tables:
                for row in table.rows:
                    content += "\n" + " | ".join(cell.text for cell in row.cells)
        else:
            content = raw.decode("utf-8-sig")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Document extraction failed: {type(exc).__name__}") from exc
    if not content.strip():
        raise HTTPException(status_code=422, detail="No extractable text was found in the document")
    digest = hashlib.sha256(raw).hexdigest()
    existing = db.query(Document).filter(Document.workspace_id == ctx["workspace"].id, Document.source_hash == digest).first()
    if existing:
        return {"id": existing.id, "filename": existing.filename, "status": existing.status, "deduplicated": True}
    safe_name = PurePosixPath(file.filename or "document").name[:255]
    document = Document(workspace_id=ctx["workspace"].id, filename=safe_name,
                        content_type=file.content_type or "application/octet-stream", status="Indexed",
                        text_content=content, source_hash=digest)
    db.add(document); db.flush()
    # Character windows with overlap keep local retrieval grounded to source excerpts.
    chunk_size, overlap = 900, 120
    chunks = []
    cursor = 0
    while cursor < len(content):
        chunk = content[cursor:cursor + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
        if cursor + chunk_size >= len(content):
            break
        cursor += chunk_size - overlap
    for index, chunk in enumerate(chunks):
        db.add(DocumentChunk(workspace_id=ctx["workspace"].id, document_id=document.id,
                             chunk_index=index, chunk_text=chunk,
                             metadata_json={"filename": safe_name, "source_hash": digest}))
    db.commit(); db.refresh(document)
    return {"id": document.id, "filename": document.filename, "status": document.status,
            "characters": len(content), "chunks": len(chunks), "source_hash": digest}


@app.get("/api/v1/knowledge/search", tags=["knowledge"])
def knowledge_search(q: str = Query(min_length=2, max_length=500), limit: int = Query(5, ge=1, le=20), ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    terms = {t.lower() for t in q.split() if len(t) > 2}
    chunks = db.query(DocumentChunk).filter(DocumentChunk.workspace_id == ctx["workspace"].id).all()
    ranked = []
    for chunk in chunks:
        tokens = {t.strip(".,:;!?()[]{}").lower() for t in chunk.chunk_text.split()}
        overlap = len(tokens & terms)
        if overlap:
            ranked.append({"document_id": chunk.document_id, "chunk_id": chunk.id,
                           "filename": chunk.metadata_json.get("filename", ""), "text": chunk.chunk_text[:1200],
                           "matched_terms": overlap, "retrieval": "local keyword overlap"})
    return {"items": sorted(ranked, key=lambda x: x["matched_terms"], reverse=True)[:limit], "query": q,
            "note": "Local development retrieval uses local keyword overlap. Configure pgvector and an embedding provider for semantic retrieval."}


@app.get("/api/v1/export/leads.csv", tags=["exports"])
def export_leads(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(Lead).filter(Lead.workspace_id == ctx["workspace"].id).order_by(Lead.score.desc()).all()
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(["lead_id", "company", "industry", "country", "contact", "email", "status", "score", "score_category", "synthetic"])
    for lead in rows:
        company = db.get(Company, lead.company_id); contact = db.get(Contact, lead.contact_id) if lead.contact_id else None
        writer.writerow([lead.id, company.name if company else "", company.industry if company else "", company.country if company else "", f"{contact.first_name} {contact.last_name}" if contact else "", contact.email if contact else "", lead.status, lead.score, lead.score_category, lead.is_synthetic])
    output.seek(0)
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=revenueos-leads.csv"})


@app.post("/api/v1/demo/reset", tags=["demo"])
def reset_demo(ctx: dict = Depends(require_roles("Owner", "Administrator")) , db: Session = Depends(get_db)):
    if not ctx["workspace"].is_demo: raise HTTPException(status_code=403, detail="Only demo workspace can be reset")
    wid = ctx["workspace"].id
    for model in [Activity, Approval, EmailMessage, Task, Meeting, Deal, LeadScoreHistory, Lead, Contact, Company, Campaign, DocumentChunk, Document, WorkflowExecution, Notification, AuditLog, ResearchRecord]:
        db.query(model).filter(model.workspace_id == wid).delete(synchronize_session=False)
    db.commit()
    seed_demo(db, force=True)
    return {"status": "reset", "message": "Demo workspace data has been regenerated."}

# ---------------------------- Supporting modules / module data APIs ----------------------------
@app.get("/api/v1/contacts", tags=["contacts"])
def list_contacts(q: str | None = None, limit: int = Query(100, ge=1, le=250), ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    query = db.query(Contact).filter(Contact.workspace_id == ctx["workspace"].id)
    if q: query = query.filter(or_(Contact.first_name.ilike(f"%{q}%"), Contact.last_name.ilike(f"%{q}%"), Contact.email.ilike(f"%{q}%"), Contact.title.ilike(f"%{q}%")))
    rows = query.order_by(Contact.last_name).limit(limit).all()
    return {"items": [{"id": c.id, "company_id": c.company_id, "first_name": c.first_name, "last_name": c.last_name,
                       "name": f"{c.first_name} {c.last_name}", "email": c.email, "title": c.title,
                       "verification_status": c.verification_status, "is_synthetic": c.is_synthetic} for c in rows], "total": len(rows)}


@app.get("/api/v1/campaigns", tags=["campaigns"])
def list_campaigns(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(Campaign).filter(Campaign.workspace_id == ctx["workspace"].id).order_by(Campaign.created_at.desc()).all()
    return {"items": [{"id": c.id, "name": c.name, "status": c.status, "channel": c.channel, "daily_limit": c.daily_limit, "is_synthetic": c.is_synthetic} for c in rows], "total": len(rows)}


@app.get("/api/v1/meetings", tags=["meetings"])
def list_meetings(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(Meeting).filter(Meeting.workspace_id == ctx["workspace"].id).order_by(Meeting.starts_at.desc()).all()
    return {"items": [{"id": m.id, "lead_id": m.lead_id, "title": m.title, "starts_at": m.starts_at.isoformat(), "ends_at": m.ends_at.isoformat(), "status": m.status, "provider": m.provider} for m in rows], "total": len(rows)}


@app.get("/api/v1/notifications", tags=["notifications"])
def list_notifications(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter(Notification.workspace_id == ctx["workspace"].id).order_by(Notification.created_at.desc()).limit(100).all()
    return {"items": [{"id": n.id, "title": n.title, "body": n.body, "severity": n.severity, "read": bool(n.read_at), "created_at": n.created_at.isoformat()} for n in rows], "total": len(rows)}


@app.get("/api/v1/knowledge/documents", tags=["knowledge"])
def list_documents(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(Document).filter(Document.workspace_id == ctx["workspace"].id).order_by(Document.created_at.desc()).all()
    return {"items": [{"id": d.id, "filename": d.filename, "content_type": d.content_type, "status": d.status, "characters": len(d.text_content), "created_at": d.created_at.isoformat()} for d in rows], "total": len(rows)}


@app.get("/api/v1/audit-logs", tags=["audit"])
def list_audit_logs(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(AuditLog).filter(AuditLog.workspace_id == ctx["workspace"].id).order_by(AuditLog.created_at.desc()).limit(100).all()
    return {"items": [{"id": a.id, "action": a.action, "resource_type": a.resource_type, "resource_id": a.resource_id, "details": a.details, "created_at": a.created_at.isoformat()} for a in rows], "total": len(rows)}


@app.get("/api/v1/costs", tags=["costs"])
def costs(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    rows = db.query(WorkflowExecution).filter(WorkflowExecution.workspace_id == ctx["workspace"].id).all()
    return {"total_estimated_usd": round(sum(x.estimated_cost for x in rows), 4), "provider_usage_available": False,
            "tokens_available": False, "items": [{"workflow": x.workflow_name, "estimated_cost_usd": x.estimated_cost, "status": x.status, "created_at": x.created_at.isoformat()} for x in rows]}


@app.get("/api/v1/integrations", tags=["integrations"])
def integrations(ctx: dict = Depends(current_context), db: Session = Depends(get_db)):
    env_names = {
        "Gmail": "GOOGLE_CLIENT_ID", "Microsoft Outlook": "MICROSOFT_CLIENT_ID", "Slack": "SLACK_BOT_TOKEN",
        "Telegram": "TELEGRAM_BOT_TOKEN", "HubSpot": "HUBSPOT_ACCESS_TOKEN", "Salesforce": "SALESFORCE_CLIENT_ID",
        "Firecrawl": "FIRECRAWL_API_KEY", "Tavily": "TAVILY_API_KEY", "Hunter": "HUNTER_API_KEY",
        "Apollo": "APOLLO_API_KEY", "Gemini": "GEMINI_API_KEY", "Groq": "GROQ_API_KEY",
        "OpenAI-compatible": "OPENAI_BASE_URL", "Ollama": "OLLAMA_BASE_URL", "Neo4j": "NEO4J_URI",
        "n8n": "N8N_API_BASE_URL", "Google Calendar": "GOOGLE_CLIENT_ID", "Google Sheets": "GOOGLE_CLIENT_ID",
        "Google Drive/Docs": "GOOGLE_CLIENT_ID", "Notion": "NOTION_API_KEY",
    }
    rows = []
    for name, env_name in env_names.items():
        configured = bool(__import__("os").getenv(env_name))
        rows.append({"name": name, "status": "Configured · connection test required" if configured else "Not configured",
                     "configured": configured, "verified": False, "required_env": env_name,
                     "last_sync": None, "capability": "Available after credential setup"})
    database_name = "SQLite" if settings.database_url.startswith("sqlite") else "PostgreSQL"
    database_verified = False
    try:
        db.execute(select(1))
        database_verified = True
    except Exception:
        database_verified = False
    redis_configured = bool(__import__("os").getenv("REDIS_URL"))
    rows.extend([
        {"name": database_name, "status": "Connected" if database_verified else "Connection check failed", "configured": True, "verified": database_verified, "required_env": "DATABASE_URL", "last_sync": None, "capability": "Transactional database"},
        {"name": "Redis", "status": "Configured · connection test required" if redis_configured else "Not configured", "configured": redis_configured, "verified": False, "required_env": "REDIS_URL", "last_sync": None, "capability": "Background queues and caching"},
        {"name": "Mailpit", "status": "SMTP enabled · sandbox handshake not tested" if settings.smtp_enabled else "Available in Compose profile; SMTP disabled", "configured": settings.smtp_enabled, "verified": False, "required_env": "SMTP_ENABLED", "last_sync": None, "capability": "Local email sandbox"},
    ])
    return {"items": rows, "note": "Configured means a credential/environment value exists. Only a successful provider handshake should be labeled connected."}


@app.get("/api/v1/agents/catalog", tags=["ai"])
def agent_catalog(ctx: dict = Depends(current_context)):
    """Expose static agent responsibilities without exposing provider secrets."""
    return {"items": get_agent_catalog(), "provider_adapters_configured": ProviderRegistry.from_environment().names(),
            "execution_mode": "provider-backed when configured; deterministic planning otherwise"}


@app.get("/api/v1/automation/catalog", tags=["automation"])
def automation_catalog():
    names = [
        ("WF-01", "AI Command Orchestrator", "ai-command-orchestrator", "Webhook"),
        ("WF-02", "Company Discovery", "company-discovery", "Webhook"),
        ("WF-03", "Company Website Research", "company-website-research", "Webhook"),
        ("WF-04", "Contact Enrichment", "contact-enrichment", "Webhook"),
        ("WF-05", "Email Verification", "email-verification", "Webhook"),
        ("WF-06", "Lead Qualification", "lead-qualification", "Webhook"),
        ("WF-07", "Business Pain Point Detection", "business-pain-point-detection", "Webhook"),
        ("WF-08", "Personalized Email Generation", "personalized-email-generation", "Webhook"),
        ("WF-09", "Human Approval", "human-approval", "Webhook"),
        ("WF-10", "Email Delivery", "email-delivery", "Webhook"),
        ("WF-11", "Follow-up Scheduler", "follow-up-scheduler", "Schedule"),
        ("WF-12", "Incoming Email Processing", "incoming-email-processing", "Webhook"),
        ("WF-13", "AI Reply Classification", "ai-reply-classification", "Webhook"),
        ("WF-14", "Meeting Scheduling", "meeting-scheduling", "Webhook"),
        ("WF-15", "CRM Synchronization", "crm-synchronization", "Webhook"),
        ("WF-16", "Duplicate Detection", "duplicate-detection", "Schedule"),
        ("WF-17", "Daily Sales Report", "daily-sales-report", "Schedule"),
        ("WF-18", "Slack and Telegram Notifications", "slack-telegram-notifications", "Webhook"),
        ("WF-19", "Knowledge Base Ingestion", "knowledge-base-ingestion", "Webhook"),
        ("WF-20", "AI Memory Management", "ai-memory-management", "Webhook"),
        ("WF-21", "API Cost Monitoring", "api-cost-monitoring", "Schedule"),
        ("WF-22", "Centralized Error Handling", "centralized-error-handling", "Error Trigger"),
        ("WF-23", "Scheduled Company Re-research", "scheduled-company-reresearch", "Schedule"),
        ("WF-24", "Lead Import and Cleanup", "lead-import-cleanup", "Webhook"),
        ("WF-25", "Deal Stage Automation", "deal-stage-automation", "Webhook"),
    ]
    return {"items": [{"code": c, "name": n, "key": k, "trigger": t, "export": f"{c.lower()}_{k}.json", "active": False} for c, n, k, t in names], "total": len(names)}
