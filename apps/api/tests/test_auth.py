from app.config import settings


def test_workspace_access(client):
    if settings.local_demo:
        assert client.get("/api/v1/dashboard").status_code == 200
        assert client.get("/api/v1/workspace/profile").json()["workspace"]["is_demo"]
        for action in ("login", "register"):
            assert client.post(f"/api/v1/auth/{action}", json={}).status_code == 404
        return

    assert client.get("/api/v1/dashboard").status_code == 401
    registration = client.post("/api/v1/auth/register", json={
        "email": "new-workspace@example.com", "full_name": "Taylor Example",
        "password": "StrongPassword-2026-Unique", "organization_name": "Example Test Org",
    })
    assert registration.status_code == 200
    token = registration.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "new-workspace@example.com"
    login = client.post("/api/v1/auth/login", json={"email": "new-workspace@example.com", "password": "StrongPassword-2026-Unique"})
    assert login.status_code == 200
