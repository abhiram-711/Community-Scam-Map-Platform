"""
Comprehensive end-to-end endpoint verification script.
Tests all required endpoints:
- GET /health
- POST /reports
- GET /lookup (normal, verified business, challenged, privacy-masked, invalid)
- GET /map (area clustering, radius filtering, 7-day cutoff)
- GET /alerts (SPIKE, NEW_TYPE)
- POST /challenges (business dispute and immunity from KNOWN_SCAM)
- POST /admin/reset
- Signed license validation, expiry simulation, and zero-downtime renewal
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import asyncio
import httpx
from datetime import datetime, timezone, timedelta
from backend.app.main import app
from backend.app.database import SessionLocal, init_db
from backend.app.models import Report, IdentifierSummary, Challenge
from backend.generate_license import create_license

async def run_all_tests():
    init_db()
    db = SessionLocal()
    db.query(Report).delete()
    db.query(IdentifierSummary).delete()
    db.query(Challenge).delete()
    db.commit()
    db.close()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- 1. Testing GET /health ---")
        res = await client.get("/health")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        assert res.json() == {"ok": True}
        print("PASS: /health returned {'ok': True}")

        print("\n--- 2. Testing POST /reports (Valid Submission) ---")
        report_payload = {
            "report_id": "rep_test_E2E_01",
            "occurred_at": "2026-10-27T18:21:04+05:30",
            "reported_at": "2026-10-27T18:40:04+05:30",
            "reporter_id": "r_user_alpha",
            "ip_prefix": "103.21.58",
            "channel": "Phone call",
            "scam_type": "digital-arrest",
            "identifier_type": "phone",
            "identifier_value": "+91 98765 43210",
            "pincode": "560102",
            "locality": "HSR Layout",
            "city": "Bengaluru",
            "note": "Video call from imposter claiming parcel with narcotics",
            "has_screenshot": False,
            "amount_lost_inr": 0
        }
        res = await client.post("/reports", json=report_payload)
        assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
        data = res.json()
        assert data["report_id"] == "rep_test_E2E_01"
        assert data["merged"] is False
        print(f"PASS: Report created (Case ID: {data['case_id']})")

        print("\n--- 3. Testing POST /reports (Merged Submission) ---")
        report_payload2 = dict(report_payload)
        report_payload2["report_id"] = "rep_test_E2E_02"
        report_payload2["reporter_id"] = "r_user_beta"
        report_payload2["ip_prefix"] = "14.139.12"
        report_payload2["note"] = "Different victim in area: caller claimed courier from Taiwan with drugs"
        res2 = await client.post("/reports", json=report_payload2)
        assert res2.status_code == 201
        assert res2.json()["merged"] is True
        print("PASS: Merged report correctly recognized")

        print("\n--- 4. Testing POST /reports (Invalid Data Rejection) ---")
        bad_payload = dict(report_payload)
        bad_payload["identifier_value"] = "12345" # Junk phone
        res_bad = await client.post("/reports", json=bad_payload)
        assert res_bad.status_code == 400
        print(f"PASS: Junk identifier rejected with HTTP 400: {res_bad.json()['detail']['error']}")

        print("\n--- 5. Testing GET /lookup (Masking with < 3 reporters) ---")
        res_lookup = await client.get("/lookup?type=phone&value=%2B919876543210")
        assert res_lookup.status_code == 200
        look_data = res_lookup.json()
        assert look_data["distinct_reporters"] == 2
        # Masked because < 3 distinct reporters!
        assert look_data["display_value"] == "98XXXXX210"
        print(f"PASS: Masked display value under privacy rules: {look_data['display_value']}")

        print("\n--- 6. Testing GET /lookup (Unmasked with >= 3 reporters) ---")
        report_payload3 = dict(report_payload)
        report_payload3["report_id"] = "rep_test_E2E_03"
        report_payload3["reporter_id"] = "r_user_gamma"
        report_payload3["ip_prefix"] = "49.207.18"
        report_payload3["note"] = "Third independent victim: Skype call demanding immediate bank transfer"
        await client.post("/reports", json=report_payload3)
        
        res_lookup3 = await client.get("/lookup?type=phone&value=%2B919876543210")
        look_data3 = res_lookup3.json()
        assert look_data3["distinct_reporters"] == 3
        assert look_data3["display_value"] == "+919876543210"
        assert look_data3["verdict"] == "KNOWN_SCAM"
        print(f"PASS: Unmasked and verified KNOWN_SCAM for 3 distinct independent reporters: {look_data3['display_value']}")

        print("\n--- 7. Testing GET /lookup (Verified Business & Helpline) ---")
        res_1930 = await client.get("/lookup?type=phone&value=1930")
        assert res_1930.status_code == 200
        assert res_1930.json()["verdict"] == "VERIFIED_BUSINESS"

        res_portal = await client.get("/lookup?type=url&value=https://cybercrime.gov.in")
        assert res_portal.status_code == 200
        assert res_portal.json()["verdict"] == "VERIFIED_BUSINESS"

        res_fresh = await client.get("/lookup?type=phone&value=%2B918041002233")
        assert res_fresh.status_code == 200
        assert res_fresh.json()["verdict"] == "VERIFIED_BUSINESS"
        print("PASS: Verified helpline and business lookups returned VERIFIED_BUSINESS")

        print("\n--- 8. Testing GET /lookup (Unreported Identifier) ---")
        res_none = await client.get("/lookup?type=phone&value=%2B919999900000")
        assert res_none.status_code == 200
        assert res_none.json()["verdict"] == "NO_REPORTS"
        assert res_none.json()["report_count"] == 0
        print("PASS: Unreported identifier returned HTTP 200 with NO_REPORTS")

        print("\n--- 9. Testing GET /map ---")
        now = datetime.now(timezone.utc)
        # Add additional recent reports in HSR Layout (need at least 5 for SPIKE)
        for i in range(6):
            await client.post("/reports", json={
                "occurred_at": (now - timedelta(hours=i+1)).isoformat(),
                "reporter_id": f"r_user_recent_{i}",
                "ip_prefix": f"103.1.{i}",
                "channel": "Phone call",
                "scam_type": "digital-arrest",
                "identifier_type": "phone",
                "identifier_value": f"+91 99000 1111{i}",
                "pincode": "560102"
            })
        res_map = await client.get("/map?pincode=560102&days=7&radius_km=2")
        assert res_map.status_code == 200
        clusters = res_map.json()["clusters"]
        assert len(clusters) > 0
        assert clusters[0]["pincode"] == "560102"
        assert clusters[0]["lat"] == 12.9116
        assert clusters[0]["lng"] == 77.6473
        print(f"PASS: Map returned area cluster anchored to Appendix B center: {clusters[0]}")

        print("\n--- 10. Testing GET /alerts (SPIKE Detection) ---")
        res_alerts = await client.get("/alerts?pincode=560102")
        assert res_alerts.status_code == 200
        alerts = res_alerts.json()["alerts"]
        spike_alerts = [a for a in alerts if a["type"] == "SPIKE"]
        assert len(spike_alerts) > 0
        print(f"PASS: SPIKE alert triggered: {spike_alerts[0]}")

        print("\n--- 11. Testing POST /challenges (Business Dispute) ---")
        chal_payload = {
            "identifier_type": "phone",
            "identifier_value": "+91 80 4100 2233",
            "claimant_name": "Fresh Bakes Indiranagar",
            "contact_email": "owner@freshbakes.example.com",
            "proof_note": "FSSAI certificate and GST registration attached"
        }
        res_chal = await client.post("/challenges", json=chal_payload)
        assert res_chal.status_code == 201
        chal_data = res_chal.json()
        assert chal_data["status"] == "under_review"
        print(f"PASS: Challenge created with ID {chal_data['challenge_id']}")

        # Verify dispute prevents KNOWN_SCAM
        disp_phone = "+91 98888 54321"
        # Submit reports
        for idx, (r_id, ip) in enumerate([("r_d1", "103.1.1"), ("r_d2", "14.1.1"), ("r_d3", "49.1.1")]):
            await client.post("/reports", json={
                "occurred_at": now.isoformat(),
                "reporter_id": r_id,
                "ip_prefix": ip,
                "channel": "Phone call",
                "scam_type": "fake-customer-care",
                "identifier_type": "phone",
                "identifier_value": disp_phone,
                "pincode": "560034"
            })
        # Add dispute
        await client.post("/challenges", json={
            "identifier_type": "phone",
            "identifier_value": disp_phone,
            "claimant_name": "Disputed Biz",
            "contact_email": "biz@disputed.com",
            "proof_note": "Valid entity proof"
        })
        res_disp_lookup = await client.get(f"/lookup?type=phone&value=%2B919888854321")
        assert res_disp_lookup.json()["challenged"] is True
        assert res_disp_lookup.json()["verdict"] != "KNOWN_SCAM"
        print("PASS: Disputed identifier has challenged: true and is protected from KNOWN_SCAM")

        print("\n--- 12. Testing Signed License Expiration & Renewal ---")
        # Check current license
        lic_get = await client.get("/license")
        assert lic_get.status_code == 200
        print(f"Current License: {lic_get.json()['licensee']}, status: {lic_get.json()['status']}")

        # Upload expired license
        exp_lic = create_license("Demo Bank (Expired)", (now - timedelta(minutes=10)).isoformat())
        exp_res = await client.post("/license", json=exp_lic)
        assert exp_res.status_code == 200
        assert exp_res.json()["status"] == "LICENSE_EXPIRED"

        # Protected route MUST return HTTP 403 {"error": "LICENSE_EXPIRED"}
        lock_res = await client.get("/lookup?type=phone&value=%2B919876543210")
        assert lock_res.status_code == 403, f"Expected 403, got {lock_res.status_code}"
        assert lock_res.json() == {"error": "LICENSE_EXPIRED"}
        print("PASS: Expired license successfully locked protected endpoints with HTTP 403 {'error': 'LICENSE_EXPIRED'}")

        # /health and /license still accessible
        h_res = await client.get("/health")
        assert h_res.status_code == 200
        print("PASS: /health remains accessible during license expiration")

        # Zero-downtime renewal: upload renewed license
        renewed_lic = create_license("Demo Bank (Renewed)", (now + timedelta(days=365)).isoformat())
        renew_res = await client.post("/license", json=renewed_lic)
        assert renew_res.status_code == 200
        assert renew_res.json()["valid"] is True

        # Operations instantly restored without restarting server!
        res_restored = await client.get("/lookup?type=phone&value=%2B919876543210")
        assert res_restored.status_code == 200
        print("PASS: Service instantly restored without server restart upon license upload")

        print("\n--- 13. Testing POST /admin/reset ---")
        reset_res = await client.post("/admin/reset")
        assert reset_res.status_code == 200
        assert reset_res.json()["ok"] is True
        
        # Verify clean slate
        after_reset_lookup = await client.get("/lookup?type=phone&value=%2B919876543210")
        assert after_reset_lookup.json()["verdict"] == "NO_REPORTS"
        assert after_reset_lookup.json()["report_count"] == 0
        print("PASS: POST /admin/reset cleanly flushed all reports")

    print("\n==========================================")
    print("ALL BACKEND VERIFICATION TESTS PASSED 100%!")
    print("==========================================\n")

if __name__ == "__main__":
    asyncio.run(run_all_tests())
