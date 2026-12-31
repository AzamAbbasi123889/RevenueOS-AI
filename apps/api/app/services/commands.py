from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..models import Approval, WorkflowExecution


def parse_objective(text: str) -> dict:
    count_match = re.search(r"\b(\d{1,4})\b", text)
    countries = ["United Kingdom", "Australia", "Germany", "Canada", "India", "United States"]
    country = next((c for c in countries if c.lower() in text.lower()), None)
    industry_terms = ["saas", "software", "digital marketing", "marketing agencies", "healthcare", "fintech", "logistics"]
    industry = next((x.title() for x in industry_terms if x in text.lower()), "Software")
    return {
        "goal": text.strip(), "limit": min(int(count_match.group(1)), 250) if count_match else 25,
        "country": country, "industry": industry,
        "actions": ["discover_companies", "research_companies", "qualify_leads", "prepare_outreach"],
        "sensitive_actions_require_approval": True,
    }


def create_execution_and_approval(db: Session, workspace_id: str, user_id: str, objective: str) -> tuple[WorkflowExecution, Approval]:
    plan = parse_objective(objective)
    live = bool(os.getenv("TAVILY_API_KEY"))
    if live:
        plan["limit"] = min(plan["limit"], 20)
        plan["actions"] = ["search_web", "score_candidates"]
    execution = WorkflowExecution(
        workspace_id=workspace_id, workflow_key="ai-command-orchestrator", workflow_name="AI Command Orchestrator",
        status="Waiting for Approval", trigger_source="command-center", input_json={"objective": objective},
        output_json={"plan": plan}, started_at=datetime.now(timezone.utc),
    )
    db.add(execution)
    db.flush()
    action = {"execution_id": execution.id, "plan": plan, "operation": "live_search" if live else "demo_company_discovery"}
    digest = hashlib.sha256(json.dumps(action, sort_keys=True).encode()).hexdigest()
    approval = Approval(
        workspace_id=workspace_id, requested_by=user_id, action_type="research_execution",
        title=f"Approve research: {plan['limit']} {plan['industry']} companies",
        description="Search public websites with Tavily. Verify candidates before outreach." if live else "Search stored records.",
        proposed_action=action, action_hash=digest, status="Pending", risk_level="Low", estimated_cost=0.0,
    )
    db.add(approval)
    db.commit()
    db.refresh(execution)
    db.refresh(approval)
    return execution, approval
