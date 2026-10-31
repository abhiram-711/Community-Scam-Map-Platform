"""
Automated tests for Signed Licensing System.
Verifies Ed25519 signature checks, live expiry, exemption of /health and /license, and zero-downtime renewal.
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.licensing import license_manager
from backend.generate_license import create_license

client = TestClient(app)

def test_license_status_endpoint():
    res = client.get("/license")
    assert res.status_code == 200
    data = res.json()
    assert "licensee" in data
    assert "status" in data

def test_license_expiry_and_renewal_flow():
    now = datetime.now(timezone.utc)
    
    # 1. Upload an expired license (expired 10 minutes ago)
    expired_lic = create_license("Demo Bank (Expired)", (now - timedelta(minutes=10)).isoformat())
    post_res = client.post("/license", json=expired_lic)
    assert post_res.status_code == 200
    assert post_res.json()["status"] == "LICENSE_EXPIRED"

    # 2. Verify protected endpoints return 403 {"error": "LICENSE_EXPIRED"}
    res_reports = client.get("/lookup?type=phone&value=%2B919876543210")
    assert res_reports.status_code == 403
    assert res_reports.json() == {"error": "LICENSE_EXPIRED"}

    res_map = client.get("/map")
    assert res_map.status_code == 403
    assert res_map.json() == {"error": "LICENSE_EXPIRED"}

    # 3. Verify /health and /license still work even when license is expired
    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json() == {"ok": True}

    lic_res = client.get("/license")
    assert lic_res.status_code == 200

    # 4. Upload renewed valid license (valid for 1 year)
    valid_lic = create_license("Demo Bank (Renewed)", (now + timedelta(days=365)).isoformat())
    renew_res = client.post("/license", json=valid_lic)
    assert renew_res.status_code == 200
    assert renew_res.json()["valid"] is True

    # 5. Verify protected endpoints immediately work again WITHOUT restarting server!
    res_lookup_after = client.get("/lookup?type=phone&value=%2B919876543210")
    assert res_lookup_after.status_code == 200

def test_tampered_signature_rejected():
    now = datetime.now(timezone.utc)
    lic = create_license("Demo Bank", (now + timedelta(days=30)).isoformat())
    # Tamper licensee name without updating signature
    lic["licensee"] = "Attacker Bank"
    res = client.post("/license", json=lic)
    assert res.status_code == 400
    assert res.json()["detail"]["error"] == "INVALID_SIGNATURE"
    assert client.get("/license").json()["valid"] is True
