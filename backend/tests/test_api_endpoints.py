"""
Full Integration Tests for all Community Scam Map Public and Admin API Endpoints.
Verifies GET /health, POST /reports, GET /lookup, GET /map, GET /alerts, POST /challenges, POST /admin/reset.
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import SessionLocal, init_db
from backend.app.models import Report, IdentifierSummary, Challenge

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean_database():
    """Ensure clean database before each test."""
    init_db()
    db = SessionLocal()
    db.query(Report).delete()
    db.query(IdentifierSummary).delete()
    db.query(Challenge).delete()
    db.commit()
    db.close()
    yield

def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"ok": True}

def test_report_submission_success():
    payload = {
        "report_id": "rep_test_001",
        "occurred_at": "2026-10-27T18:21:04+05:30",
        "reported_at": "2026-10-27T18:40:04+05:30",
        "reporter_id": "r_7c2d91aa",
        "ip_prefix": "103.21.58",
        "channel": "Phone call",
        "scam_type": "digital-arrest",
        "identifier_type": "phone",
        "identifier_value": "+91 98765 43210",
        "pincode": "560102",
        "locality": "HSR Layout",
        "city": "Bengaluru",
        "note": "Video call from a man in police uniform claiming drugs in my courier",
        "has_screenshot": False,
        "amount_lost_inr": 0
    }
    res = client.post("/reports", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert data["report_id"] == "rep_test_001"
    assert "case_id" in data
    assert data["merged"] is False

    # Second submission for same identifier -> merged is True
    payload2 = dict(payload)
    payload2["report_id"] = "rep_test_002"
    payload2["reporter_id"] = "r_other_user"
    payload2["ip_prefix"] = "14.139.12"
    res2 = client.post("/reports", json=payload2)
    assert res2.status_code == 201
    assert res2.json()["merged"] is True

def test_report_submission_invalid_data():
    # Invalid phone like '12345'
    payload = {
        "occurred_at": "2026-10-27T18:21:04+05:30",
        "reporter_id": "r_test",
        "ip_prefix": "103.1.1",
        "channel": "Phone call",
        "scam_type": "digital-arrest",
        "identifier_type": "phone",
        "identifier_value": "12345", # JUNK
        "pincode": "560102"
    }
    res = client.post("/reports", json=payload)
    assert res.status_code == 400
    assert "error" in res.json()["detail"]

def test_lookup_unreported_number():
    res = client.get("/lookup?type=phone&value=%2B919999988888")
    assert res.status_code == 200
    data = res.json()
    assert data["verdict"] == "NO_REPORTS"
    assert data["report_count"] == 0
    assert data["distinct_reporters"] == 0
    assert data["challenged"] is False

def test_lookup_verified_business_and_helplines():
    # National Cybercrime Helpline 1930
    res = client.get("/lookup?type=phone&value=1930")
    assert res.status_code == 200
    assert res.json()["verdict"] == "VERIFIED_BUSINESS"

    # Official Cybercrime portal URL
    res2 = client.get("/lookup?type=url&value=https://cybercrime.gov.in")
    assert res2.status_code == 200
    assert res2.json()["verdict"] == "VERIFIED_BUSINESS"

    # Fresh Bakes
    res3 = client.get("/lookup?type=phone&value=%2B918041002233")
    assert res3.status_code == 200
    assert res3.json()["verdict"] == "VERIFIED_BUSINESS"

def test_lookup_number_formatting_equivalence():
    # Submit report for +91 98765 43210
    payload = {
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "reporter_id": "r_user_a",
        "ip_prefix": "103.1.1",
        "channel": "Phone call",
        "scam_type": "digital-arrest",
        "identifier_type": "phone",
        "identifier_value": "+91 98765 43210",
        "pincode": "560102"
    }
    client.post("/reports", json=payload)

    # Lookup with different format: 09876543210
    res1 = client.get("/lookup?type=phone&value=09876543210")
    # Lookup with standard format: +919876543210
    res2 = client.get("/lookup?type=phone&value=%2B919876543210")

    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res1.json()["verdict"] == res2.json()["verdict"]
    assert res1.json()["report_count"] == res2.json()["report_count"]

def test_lookup_masking_privacy():
    # Only 1 report submitted: should be masked
    payload = {
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "reporter_id": "r_user_solo",
        "ip_prefix": "103.1.1",
        "channel": "Phone call",
        "scam_type": "digital-arrest",
        "identifier_type": "phone",
        "identifier_value": "+91 98765 99999",
        "pincode": "560102"
    }
    client.post("/reports", json=payload)

    res = client.get("/lookup?type=phone&value=%2B919876599999")
    assert res.status_code == 200
    assert res.json()["display_value"] == "98XXXXX999"

    # Add 2 more distinct reporters -> should unmask
    for idx, r_id in enumerate(["r_rep_2", "r_rep_3"]):
        client.post("/reports", json={
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "reporter_id": r_id,
            "ip_prefix": f"14.139.{idx}",
            "channel": "Phone call",
            "scam_type": "digital-arrest",
            "identifier_type": "phone",
            "identifier_value": "+91 98765 99999",
            "pincode": "560102"
        })

    res2 = client.get("/lookup?type=phone&value=%2B919876599999")
    assert res2.status_code == 200
    assert res2.json()["display_value"] == "+919876599999"

def test_map_and_alerts():
    now = datetime.now(timezone.utc)
    # Add reports in HSR Layout (560102) within last 24h
    for i in range(6):
        client.post("/reports", json={
            "occurred_at": (now - timedelta(hours=i + 1)).isoformat(),
            "reporter_id": f"r_map_{i}",
            "ip_prefix": f"103.1.{i}",
            "channel": "Phone call",
            "scam_type": "digital-arrest",
            "identifier_type": "phone",
            "identifier_value": f"+91 91111 2222{i}",
            "pincode": "560102"
        })

    # GET /map?pincode=560102&days=7&radius_km=2
    map_res = client.get("/map?pincode=560102&days=7&radius_km=2")
    assert map_res.status_code == 200
    clusters = map_res.json()["clusters"]
    assert len(clusters) > 0
    assert clusters[0]["pincode"] == "560102"
    assert clusters[0]["lat"] == 12.9116
    assert clusters[0]["lng"] == 77.6473

    # GET /alerts?pincode=560102 -> should detect SPIKE
    alert_res = client.get("/alerts?pincode=560102")
    assert alert_res.status_code == 200
    alerts = alert_res.json()["alerts"]
    spike_alerts = [a for a in alerts if a["type"] == "SPIKE"]
    assert len(spike_alerts) > 0

def test_business_challenge_flow():
    # Submit a challenge
    chal_payload = {
        "identifier_type": "phone",
        "identifier_value": "+91 80 4100 9999",
        "claimant_name": "Test Local Enterprise",
        "contact_email": "owner@enterprise.com",
        "proof_note": "Business registration copy provided"
    }
    res = client.post("/challenges", json=chal_payload)
    assert res.status_code == 201
    assert res.json()["status"] == "under_review"

    # Lookup must now show challenged: true and NEVER KNOWN_SCAM
    lookup_res = client.get("/lookup?type=phone&value=%2B918041009999")
    assert lookup_res.status_code == 200
    assert lookup_res.json()["challenged"] is True
    assert lookup_res.json()["verdict"] != "KNOWN_SCAM"

def test_approved_challenge_is_verified_in_lookup():
    challenge = client.post("/challenges", json={
        "identifier_type": "phone",
        "identifier_value": "+91 80 4100 9999",
        "claimant_name": "Test Local Enterprise",
        "contact_email": "owner@enterprise.com",
        "proof_note": "Business registration copy provided"
    })
    assert challenge.status_code == 201

    review = client.post(
        f"/admin/moderator/challenges/{challenge.json()['challenge_id']}/review",
        json={"status": "approved", "note": "Documentation verified"}
    )
    assert review.status_code == 200

    lookup = client.get("/lookup?type=phone&value=%2B918041009999")
    assert lookup.status_code == 200
    assert lookup.json()["verdict"] == "VERIFIED_BUSINESS"
    assert lookup.json()["entity_name"] == "Test Local Enterprise"

def test_admin_reset():
    res = client.post("/admin/reset")
    assert res.status_code == 200
    assert res.json()["ok"] is True
