from pathlib import Path
from fastapi.testclient import TestClient

import app.api.routes as routes_module
from app.services.local_db import LocalDatabaseService
from main import app


def test_local_auth_isolation_privacy_and_persistence(tmp_path: Path, monkeypatch):
    # Use an isolated temporary SQLite DB for this test
    test_db = LocalDatabaseService(db_path=tmp_path / "test_scamshield.db")
    monkeypatch.setattr(routes_module, "local_db", test_db)
    monkeypatch.setattr(routes_module, "_use_local", lambda: True)

    client = TestClient(app)

    # 1. Register User A
    reg_a = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Reddy",
            "email": "alice@example.com",
            "password": "Password123",
            "preferred_language": "te",
        },
    )
    assert reg_a.status_code == 200
    tok_a = reg_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {tok_a}"}

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"full_name": "Alice 2", "email": "alice@example.com", "password": "Password123"},
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "WrongPassword"})
    assert bad.status_code == 401

    # Valid login works
    login_a = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "Password123"})
    assert login_a.status_code == 200

    # Register User B
    reg_b = client.post(
        "/api/auth/register",
        json={"full_name": "Bob Rao", "email": "bob@example.com", "password": "Password456"},
    )
    assert reg_b.status_code == 200
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    # 2. User A scans a Roman Telugu message & it persists
    scan_a = client.post(
        "/api/analyze-message",
        json={
            "message": "Mee bank account ivala block avuthundi. OTP enter cheyyandi.",
            "language": "auto",
            "store_history": True,
        },
        headers=headers_a,
    )
    assert scan_a.status_code == 200
    assert scan_a.json()["saved_to_history"] is True
    scan_id_a = scan_a.json()["scan_id"]
    assert scan_id_a

    # 3. User B CANNOT see or delete User A's scan (strict user isolation)
    hist_b = client.get("/api/history", headers=headers_b)
    assert hist_b.status_code == 200
    assert hist_b.json()["count"] == 0
    assert client.get(f"/api/history/{scan_id_a}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/history/{scan_id_a}", headers=headers_b).status_code == 404

    # 4. Privacy opt-out: User A disables store_raw_messages -> raw text is NOT saved
    upd = client.put("/api/profile", json={"store_raw_messages": False, "full_name": "Alice K"}, headers=headers_a)
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Alice K"
    assert upd.json()["store_raw_messages"] is False

    scan_priv = client.post(
        "/api/analyze-message",
        json={"message": "Secret private SMS 998877 urgent KYC update", "store_history": True},
        headers=headers_a,
    )
    assert scan_priv.status_code == 200
    detail = client.get(f"/api/history/{scan_priv.json()['scan_id']}", headers=headers_a).json()
    assert detail["raw_content_stored"] is False
    assert detail["message_text"] is None

    # 5. Saved report & chat history persist
    rep = client.post(
        "/api/saved-reports",
        json={"scan_id": scan_id_a, "report_title": "KYC Alert"},
        headers=headers_a,
    )
    assert rep.status_code == 200
    assert client.get("/api/saved-reports", headers=headers_a).json()["count"] == 1
    assert client.get("/api/saved-reports", headers=headers_b).json()["count"] == 0

    chat_res = client.post(
        "/api/chat",
        json={"message": "Naku OTP adigaru, em cheyyali?", "mode": "safety"},
        headers=headers_a,
    )
    assert chat_res.status_code == 200
    assert len(client.get("/api/chat-history", headers=headers_a).json()["messages"]) == 2

    # 6. Logout revokes token
    client.post("/api/auth/logout", headers=headers_a)
    assert client.get("/api/auth/me", headers=headers_a).status_code == 401

    # 7. Delete account cascades cleanly
    assert client.delete("/api/account", headers=headers_b).status_code == 200
    assert client.get("/api/auth/me", headers=headers_b).status_code == 401
