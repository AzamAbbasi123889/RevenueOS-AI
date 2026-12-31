from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from ..models import (
    Activity, Approval, Campaign, Company, Contact, Deal, Document, EmailMessage,
    Lead, Meeting, Membership, Organization, Task, User, WorkflowExecution, Workspace,
)
from ..security import hash_password
from .scoring import calculate_lead_score

INDUSTRIES = ["Software", "Marketing", "Financial Services", "Healthcare", "E-commerce", "Logistics", "Education", "Professional Services"]
COUNTRIES = ["United Kingdom", "Australia", "Germany", "Canada", "India", "United States"]
CITIES = ["London", "Manchester", "Sydney", "Berlin", "Toronto", "Bengaluru", "Austin", "Pune"]
PREFIX = ["Northstar", "Bluepeak", "Brightline", "Vertex", "Pioneer", "Evergreen", "Cloudwell", "Silverline", "Atlas", "Clearpath", "Aster", "Nova", "Harbor", "Summit", "Redwood"]
SUFFIX = ["Systems", "Digital", "Labs", "Works", "Partners", "Technologies", "Analytics", "Studio", "Network", "Group"]
TITLES = ["Founder", "Chief Technology Officer", "Head of Operations", "VP Engineering", "Marketing Director", "Business Development Lead"]


def seed_demo(db: Session, force: bool = False) -> None:
    workspace = db.query(Workspace).filter(Workspace.is_demo.is_(True)).first()
    if workspace and not force:
        return
    if workspace and force:
        user = db.query(User).filter(User.email == "demo@revenueos.local").first()
        if not user:
            raise RuntimeError("Demo owner is missing")
    else:
        org = Organization(name="RevenueOS Demo Organization")
        db.add(org)
        db.flush()
        workspace = Workspace(organization_id=org.id, name="Demo Workspace", is_demo=True)
        user = User(email="demo@revenueos.local", full_name="Demo Workspace Owner", password_hash=hash_password("DemoOnly-ChangeMe-2026!"), email_verified=True)
        db.add_all([workspace, user])
        db.flush()
        db.add(Membership(workspace_id=workspace.id, user_id=user.id, role="Owner"))
        db.flush()

    companies = []
    for i in range(150):
        name = f"{PREFIX[i % len(PREFIX)]} {SUFFIX[(i // len(PREFIX) + i) % len(SUFFIX)]} {i + 1:03d}"
        industry = INDUSTRIES[i % len(INDUSTRIES)]
        company = Company(
            workspace_id=workspace.id, name=name, domain=f"company-{i + 1:03d}.example",
            website=f"https://company-{i + 1:03d}.example", industry=industry,
            country=COUNTRIES[i % len(COUNTRIES)], city=CITIES[i % len(CITIES)],
            employee_range=["1-10", "11-50", "51-200", "201-500"][i % 4],
            description=f"Synthetic {industry.lower()} company focused on business operations, data workflows and scalable customer experiences.",
            technologies=[["Python", "PostgreSQL"], ["React", "AWS"], ["HubSpot", "Salesforce"], ["Node.js", "Docker"]][i % 4],
            hiring_signals=["AI Engineer", "Python Developer"] if i % 3 == 0 else [],
            source_urls=[f"https://company-{i + 1:03d}.example/about"], is_synthetic=True,
            last_researched_at=datetime.now(timezone.utc) - timedelta(days=i % 30),
        )
        db.add(company)
        companies.append(company)
    db.flush()

    contacts = []
    for i in range(300):
        first = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Cameron", "Drew", "Avery"][i % 10]
        last = ["Morgan", "Lee", "Patel", "Carter", "Reed", "Shah", "Kim", "Wright", "Brooks", "Singh"][i % 10]
        c = Contact(
            workspace_id=workspace.id, company_id=companies[(i // 2) % len(companies)].id,
            first_name=first, last_name=f"{last}{i + 1}", email=f"contact{i + 1:03d}@example.com",
            title=TITLES[i % len(TITLES)], verification_status="verified" if i % 5 == 0 else "unknown", is_synthetic=True,
        )
        db.add(c)
        contacts.append(c)
    db.flush()

    leads = []
    for i in range(200):
        company = companies[i % len(companies)]
        contact = contacts[(i % len(companies)) * 2 + (i // len(companies))]
        scoring = calculate_lead_score(company, contact)
        lead = Lead(
            workspace_id=workspace.id, company_id=company.id, contact_id=contact.id,
            status=["New Lead", "Researching", "Qualified", "Contacted", "Replied", "Interested"][i % 6],
            source="Demo dataset", score=scoring["score"], score_category=scoring["category"],
            score_factors=scoring["factors"], score_confidence=scoring["confidence"],
            next_action=scoring["next_action"], is_synthetic=True,
        )
        db.add(lead)
        leads.append(lead)
    db.flush()

    stages = ["Qualified", "Contacted", "Interested", "Meeting Scheduled", "Proposal Sent", "Negotiation", "Closed Won", "Closed Lost"]
    for i in range(50):
        db.add(Deal(
            workspace_id=workspace.id, company_id=companies[i].id, lead_id=leads[i].id,
            name=f"{companies[i].name} · Revenue automation", stage=stages[i % len(stages)],
            amount=float(2500 + (i * 475) % 22000), probability=[0.2, 0.35, 0.5, 0.65, 0.8, 0.9, 1.0, 0.0][i % 8],
        ))
    campaigns = []
    for i in range(10):
        c = Campaign(workspace_id=workspace.id, name=f"Demo outbound sequence {i + 1:02d}", status="Active" if i < 4 else "Draft", is_synthetic=True)
        db.add(c)
        campaigns.append(c)
    db.flush()
    for i in range(100):
        db.add(EmailMessage(
            workspace_id=workspace.id, lead_id=leads[i].id, campaign_id=campaigns[i % 10].id,
            direction="inbound" if i % 3 == 0 else "outbound", recipient=contacts[i].email,
            subject=f"Re: workflow efficiency at {companies[i % 150].name}",
            body="Synthetic demo conversation. No real person or company is represented.",
            status="Received" if i % 3 == 0 else "Sent", idempotency_key=f"demo-email-{i + 1:03d}",
            classification="Interested" if i % 7 == 0 else None,
        ))
    for i in range(50):
        db.add(Task(workspace_id=workspace.id, lead_id=leads[i].id, title=f"Review {companies[i].name}", priority=["High", "Medium", "Low"][i % 3], due_date=(datetime.now(timezone.utc) + timedelta(days=i % 7)).date().isoformat()))
    for i in range(20):
        start = datetime.now(timezone.utc) + timedelta(days=i % 10, hours=i % 8)
        db.add(Meeting(workspace_id=workspace.id, lead_id=leads[i].id, title=f"Discovery call · {companies[i].name}", starts_at=start, ends_at=start + timedelta(minutes=30), provider="local-sandbox"))
    for i in range(5):
        db.add(Approval(
            workspace_id=workspace.id, requested_by=user.id, action_type="email_send",
            title=f"Demo email approval {i + 1}", description="Synthetic approval request; no external email is sent.",
            proposed_action={"demo": True, "index": i}, action_hash=f"demo-approval-hash-{i + 1}",
            status="Pending" if i < 3 else "Approved", risk_level="Medium",
        ))
    for i in range(4):
        db.add(Document(workspace_id=workspace.id, filename=f"demo-sales-playbook-{i + 1}.md", content_type="text/markdown", status="Indexed", text_content="Demo content: RevenueOS helps teams research prospects, qualify leads, and coordinate approved follow-up.", source_hash=f"demo-doc-hash-{i + 1}"))
    db.add(Activity(workspace_id=workspace.id, entity_type="workspace", entity_id=workspace.id, action="demo_seeded", description="Demo workspace initialized with labeled synthetic records.", actor_id=user.id, metadata_json={"synthetic": True}))
    db.commit()
