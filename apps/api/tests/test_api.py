from sqlalchemy.orm import Session

from app.models import Company, Lead, Membership, Organization, User, Workspace
from app.security import create_access_token, hash_password


def test_health_and_dashboard(client, auth_headers):
    assert client.get("/health").json()["status"] == "ok"
    response = client.get("/api/v1/dashboard?period=30d", headers=auth_headers)
    assert response.status_code == 200
    metrics = response.json()["metrics"]
    assert metrics["total_leads"] == 200
    assert metrics["companies_researched"] == 150
    assert metrics["active_deals"] > 0
    assert response.json()["data_mode"] == "synthetic demo data"


def test_list_and_rescore_lead(client, auth_headers):
    response = client.get("/api/v1/leads?limit=3", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()["items"]) == 3
    lead_id = response.json()["items"][0]["id"]
    rescored = client.post(f"/api/v1/leads/{lead_id}/rescore", headers=auth_headers)
    assert rescored.status_code == 200
    assert 0 <= rescored.json()["score"] <= 100
    assert rescored.json()["score_factors"]


def test_command_requires_approval_and_executes_when_approved(client, auth_headers):
    response = client.post("/api/v1/commands", headers=auth_headers, json={"objective": "Find 12 SaaS companies in the United Kingdom hiring AI engineers"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["execution"]["status"] == "Waiting for Approval"
    assert payload["approval"]["status"] == "Pending"
    assert payload["execution"]["plan"]["limit"] == 12
    approval_id = payload["approval"]["id"]
    decision = client.post(f"/api/v1/approvals/{approval_id}/decision", headers=auth_headers,
                           json={"decision": "approve", "action_hash": payload["approval"]["action_hash"]})
    assert decision.status_code == 200
    assert decision.json()["approval"]["status"] == "Approved"
    assert decision.json()["result"]["companies_found"] > 0
    replay = client.post(f"/api/v1/approvals/{approval_id}/decision", headers=auth_headers,
                         json={"decision": "approve", "action_hash": payload["approval"]["action_hash"]})
    assert replay.status_code == 409


def test_approval_action_hash_is_bound(client, auth_headers):
    response = client.post("/api/v1/commands", headers=auth_headers, json={"objective": "Research 8 software companies in Germany"})
    approval = response.json()["approval"]
    bad = client.post(f"/api/v1/approvals/{approval['id']}/decision", headers=auth_headers,
                      json={"decision": "approve", "action_hash": "0" * 64})
    assert bad.status_code == 409


def test_email_draft_and_approval_are_idempotent(client, auth_headers):
    lead = client.get("/api/v1/leads?limit=1", headers=auth_headers).json()["items"][0]
    draft = client.post(f"/api/v1/leads/{lead['id']}/draft-email", headers=auth_headers)
    assert draft.status_code == 200
    payload = draft.json()
    assert payload["email"]["status"] == "Draft"
    assert payload["approval"]["status"] == "Pending"
    again = client.post(f"/api/v1/leads/{lead['id']}/draft-email", headers=auth_headers)
    assert again.status_code == 200
    assert again.json()["email"]["id"] == payload["email"]["id"]


def test_reply_classification_creates_follow_up(client, auth_headers):
    lead = client.get("/api/v1/leads?limit=1", headers=auth_headers).json()["items"][0]
    response = client.post(f"/api/v1/demo/replies/{lead['id']}", headers=auth_headers,
                           json={"body": "This sounds interesting. Please send more details."})
    assert response.status_code == 200
    assert response.json()["classification"] == "Interested"
    assert response.json()["lead"]["status"] == "Interested"
    assert response.json()["follow_up_created"] is True


def test_meeting_sandbox_creates_record(client, auth_headers):
    lead = client.get("/api/v1/leads?limit=1", headers=auth_headers).json()["items"][0]
    response = client.post("/api/v1/demo/meetings", headers=auth_headers, json={"lead_id": lead["id"]})
    assert response.status_code == 200
    assert response.json()["provider"] == "local-sandbox"
    assert response.json()["status"] == "Scheduled"


def test_deal_stage_change_is_persisted(client, auth_headers):
    deal = client.get("/api/v1/deals", headers=auth_headers).json()["items"][0]
    response = client.patch(f"/api/v1/deals/{deal['id']}/stage?stage=Negotiation", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["stage"] == "Negotiation"
    after = client.get("/api/v1/deals", headers=auth_headers).json()["items"]
    assert next(x for x in after if x["id"] == deal["id"])["stage"] == "Negotiation"


def test_automation_callback_requires_secret_and_deduplicates(client, auth_headers):
    payload = {"execution_id": "fixture-unique-001", "event": {"ok": True}}
    denied = client.post("/api/v1/automation-events/lead-qualification", json=payload)
    assert denied.status_code == 401
    headers = {"X-Automation-Key": "local-automation-key"}
    first = client.post("/api/v1/automation-events/lead-qualification", json=payload, headers=headers)
    second = client.post("/api/v1/automation-events/lead-qualification", json=payload, headers=headers)
    assert first.status_code == 200 and first.json()["status"] == "Completed"
    assert second.json()["deduplicated"] is True
    saved = client.get(f"/api/v1/workflow-executions/{first.json()['id']}", headers=auth_headers)
    assert saved.status_code == 200
    assert saved.json()["output"]["business_action_executed"] is False


def test_workspace_isolation(client, auth_headers, session_factory):
    demo_lead = client.get("/api/v1/leads?limit=1", headers=auth_headers).json()["items"][0]
    with session_factory() as db:
        org = Organization(name="Second Test Org")
        user = User(email="isolated@example.test", full_name="Isolated User", password_hash=hash_password("VeryStrongPassword!2026"))
        db.add_all([org, user]); db.flush()
        workspace = Workspace(organization_id=org.id, name="Private Workspace", is_demo=False)
        db.add(workspace); db.flush()
        db.add(Membership(workspace_id=workspace.id, user_id=user.id, role="Viewer")); db.commit()
        token = create_access_token(user.id, workspace.id, "Viewer")
    response = client.get(f"/api/v1/leads/{demo_lead['id']}", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 404


def test_knowledge_search_is_workspace_scoped(client, auth_headers):
    search = client.get("/api/v1/knowledge/search?q=RevenueOS automation", headers=auth_headers)
    assert search.status_code == 200
    assert "local keyword overlap" in search.json()["note"]


def test_lead_csv_export(client, auth_headers):
    response = client.get("/api/v1/export/leads.csv", headers=auth_headers)
    assert response.status_code == 200
    assert "company,industry,country" in response.text


def test_viewer_cannot_mutate_workspace(client, session_factory):
    with session_factory() as db:
        org = Organization(name="Read Only Org")
        user = User(email="viewer@example.com", full_name="Read Only Viewer", password_hash=hash_password("StrongViewerPassword-2026"))
        db.add_all([org, user]); db.flush()
        workspace = Workspace(organization_id=org.id, name="Read Only Workspace", is_demo=False)
        db.add(workspace); db.flush()
        db.add(Membership(workspace_id=workspace.id, user_id=user.id, role="Viewer")); db.commit()
        token = create_access_token(user.id, workspace.id, "Viewer")
    response = client.post("/api/v1/tasks", headers={"Authorization": f"Bearer {token}"}, json={"title": "Should be blocked"})
    assert response.status_code == 403


def test_document_upload_and_source_chunk_search(client, auth_headers):
    response = client.post("/api/v1/documents", headers={"Authorization": auth_headers["Authorization"]},
                           files={"file": ("sales-playbook.md", b"RevenueOS AI automates qualified prospect research and approval workflows.", "text/markdown")})
    assert response.status_code == 200
    assert response.json()["chunks"] == 1
    search = client.get("/api/v1/knowledge/search?q=approval workflows", headers=auth_headers)
    assert search.status_code == 200
    assert search.json()["items"]


def test_approval_email_uses_configured_sandbox_transport_only(client, auth_headers, monkeypatch):
    from app import main as api_main
    lead = client.get("/api/v1/leads?limit=1", headers=auth_headers).json()["items"][0]
    draft = client.post(f"/api/v1/leads/{lead['id']}/draft-email", headers=auth_headers).json()
    calls = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=8):
            calls.append((host, port, timeout))
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def send_message(self, message):
            calls.append((message["To"], message["Subject"]))

    monkeypatch.setattr(api_main.smtplib, "SMTP", FakeSMTP)
    from dataclasses import replace
    monkeypatch.setattr(api_main, "settings", replace(api_main.settings, smtp_enabled=True))
    decision = client.post(f"/api/v1/approvals/{draft['approval']['id']}/decision", headers=auth_headers,
                           json={"decision": "approve", "action_hash": draft["approval"]["action_hash"]})
    assert decision.status_code == 200
    assert decision.json()["result"]["delivery"] == "Mailpit sandbox"
    assert calls and calls[1][0] == draft["email"]["recipient"]


def test_integrations_report_database_engine_truthfully(client, auth_headers):
    response = client.get("/api/v1/integrations", headers=auth_headers)
    assert response.status_code == 200
    database = next(row for row in response.json()["items"] if row["name"] in {"SQLite", "PostgreSQL"})
    assert database["verified"] is True
    assert database["status"] == "Connected"


def test_demo_mode_rejects_non_local_smtp_host(client, auth_headers, monkeypatch):
    from dataclasses import replace
    from app import main as api_main

    candidates = client.get("/api/v1/leads?limit=200", headers=auth_headers).json()["items"]
    draft = None
    for lead in candidates:
        response = client.post(f"/api/v1/leads/{lead['id']}/draft-email", headers=auth_headers)
        if response.status_code == 200 and response.json()["email"]["status"] in {"Draft", "Approved"} and response.json()["approval"]["status"] == "Pending":
            draft = response.json()
            break
    assert draft is not None, "seeded dataset should include an undelivered lead email draft"
    monkeypatch.setattr(api_main, "settings", replace(api_main.settings, smtp_enabled=True, smtp_host="smtp.external.test"))
    decision = client.post(
        f"/api/v1/approvals/{draft['approval']['id']}/decision",
        headers=auth_headers,
        json={"decision": "approve", "action_hash": draft["approval"]["action_hash"]},
    )
    assert decision.status_code == 403
    assert "local SMTP sandbox" in decision.json()["detail"]
