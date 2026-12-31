from dataclasses import replace


def test_revenue_lifecycle_acceptance_path(client, auth_headers, monkeypatch):
    """Exercise the demo vertical slice using an isolated SMTP transport adapter."""
    from app import main as api_main

    # 1-6: command interpretation, approval gate, and lead creation.
    planned = client.post(
        "/api/v1/commands",
        headers=auth_headers,
        json={"objective": "Find 8 SaaS companies in the United Kingdom hiring AI engineers"},
    )
    assert planned.status_code == 200
    assert planned.json()["execution"]["status"] == "Waiting for Approval"
    approval = planned.json()["approval"]
    researched = client.post(
        f"/api/v1/approvals/{approval['id']}/decision",
        headers=auth_headers,
        json={"decision": "approve", "action_hash": approval["action_hash"]},
    )
    assert researched.status_code == 200
    assert researched.json()["result"]["companies_found"] > 0
    assert researched.json()["result"]["research_records_created"] > 0
    lead_id = researched.json()["result"]["lead_ids"][0]

    # 7-14: lead inspection is backed by the same workspace's persisted record.
    lead = client.get(f"/api/v1/leads/{lead_id}", headers=auth_headers)
    assert lead.status_code == 200
    assert lead.json()["score"] >= 0
    company = client.get(f"/api/v1/companies/{lead.json()['company_id']}", headers=auth_headers)
    assert company.status_code == 200 and company.json()["research_history"]

    # 15-17: generate a draft and approve delivery to the local SMTP sandbox adapter.
    draft = client.post(f"/api/v1/leads/{lead_id}/draft-email", headers=auth_headers)
    assert draft.status_code == 200
    email_approval = draft.json()["approval"]
    deliveries = []

    class SandboxSMTP:
        def __init__(self, host, port, timeout=8):
            deliveries.append({"host": host, "port": port})
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def send_message(self, message):
            deliveries.append({"to": message["To"], "subject": message["Subject"]})

    monkeypatch.setattr(api_main.smtplib, "SMTP", SandboxSMTP)
    monkeypatch.setattr(api_main, "settings", replace(api_main.settings, smtp_enabled=True))
    sent = client.post(
        f"/api/v1/approvals/{email_approval['id']}/decision",
        headers=auth_headers,
        json={"decision": "approve", "action_hash": email_approval["action_hash"]},
    )
    assert sent.status_code == 200
    assert sent.json()["result"]["delivery"] == "Mailpit sandbox"
    assert len(deliveries) == 2

    # 18-22: process a reply, create a follow-up, and book a sandbox meeting.
    reply = client.post(
        f"/api/v1/demo/replies/{lead_id}",
        headers=auth_headers,
        json={"body": "Interested. Can we schedule a meeting next week?"},
    )
    assert reply.status_code == 200
    assert reply.json()["classification"] == "Meeting Request"
    assert reply.json()["follow_up_created"] is True
    replay = client.post(
        f"/api/v1/demo/replies/{lead_id}",
        headers=auth_headers,
        json={"body": "Interested. Can we schedule a meeting next week?"},
    )
    assert replay.status_code == 200
    assert replay.json()["duplicate"] is True
    assert replay.json()["follow_up_created"] is False
    meeting = client.post("/api/v1/demo/meetings", headers=auth_headers, json={"lead_id": lead_id})
    assert meeting.status_code == 200 and meeting.json()["provider"] == "local-sandbox"

    # 23-27: refreshed DB metrics, workflow history and report export are available.
    dashboard = client.get("/api/v1/dashboard?period=all", headers=auth_headers)
    assert dashboard.status_code == 200
    assert dashboard.json()["metrics"]["total_leads"] >= 200
    assert dashboard.json()["metrics"]["emails_sent"] >= 1
    executions = client.get("/api/v1/workflow-executions?limit=20", headers=auth_headers)
    assert executions.status_code == 200
    assert any(row["id"] == planned.json()["execution"]["id"] for row in executions.json()["items"])
    export = client.get("/api/v1/export/leads.csv", headers=auth_headers)
    assert export.status_code == 200 and "company,industry,country" in export.text
