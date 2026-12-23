from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "ml_model_available" in data
    assert "integrations" in data


def test_analyze_message_endpoint():
    resp = client.post(
        "/api/analyze-message",
        json={
            "message": "Mee bank account ivala block avuthundi. OTP enter cheyyandi.",
            "language": "auto",
            "store_history": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["risk_level"] in ("SUSPICIOUS", "HIGH RISK")
    assert data["scam_category"]


def test_analyze_url_endpoint():
    resp = client.post(
        "/api/analyze-url",
        json={"url": "https://sbi.co.in.fake-login.com", "store_history": False},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["actual_domain"] == "fake-login.com"


def test_analyze_combined_endpoint():
    resp = client.post(
        "/api/analyze-combined",
        json={
            "message": "Urgent KYC update required or account blocked tonight.",
            "url": "http://hdfc-pan-verify.xyz",
            "store_history": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["overall_risk"] == "HIGH RISK"
    assert data["high_risk_warning"] is True
    assert data["url_analysis"]["actual_domain"] == "hdfc-pan-verify.xyz"


def test_protected_routes_require_auth():
    for endpoint in ("/api/history", "/api/profile"):
        resp = client.get(endpoint)
        assert resp.status_code in (401, 503)


def test_validation_rejects_empty_message():
    resp = client.post("/api/analyze-message", json={"message": ""})
    assert resp.status_code == 422
