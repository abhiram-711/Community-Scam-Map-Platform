"""
Tests for Fake/Personal Dispute Complaint Detection.
Verifies that:
1. Payment receipts showing amounts differing from claimed loss (e.g. 200 vs 400) are flagged as MISMATCH.
2. Call logs showing saved personal contacts with multi-day call histories are flagged as PERSONAL_CONTACT_HISTORY.
3. Implausible micro-amounts for Digital Arrest scams are flagged as TYPOLOGY_CONTRADICTIONS.
4. Such complaints are categorized as REJECTED / SUSPICIOUS, never LIKELY_SCAM.
"""
import pytest
from backend.app.database import SessionLocal, init_db
from backend.app.trust_engine import trust_engine
from backend.app.verification.evidence_analyzer import analyze_evidence

PAY_IMG = r"C:\Users\abhir\.gemini\antigravity\brain\2a9acbdb-3824-4240-8278-595ad9eaca3d\.user_uploaded\media_1795069203456_9f992099.jpg"
COMM_IMG = r"C:\Users\abhir\.gemini\antigravity\brain\2a9acbdb-3824-4240-8278-595ad9eaca3d\.user_uploaded\media_1795069213328_58984366.jpg"

@pytest.fixture
def db_session():
    init_db()
    db = SessionLocal()
    yield db
    db.close()


def test_amount_mismatch_and_personal_contact_rejected(db_session):
    """
    Submitting ₹400 claimed loss with a ₹200 receipt and multi-day call log with saved contact
    must result in REJECTED trust_rank and is_accepted = False.
    """
    db = db_session
    eval_res = trust_engine.evaluate_incoming_report(
        db=db,
        normalized_type="phone",
        normalized_value="+919010902117",
        reporter_id="test_reporter_dispute",
        ip_prefix="103.21.244.0/24",
        amount_lost_inr=400.0,
        payment_screenshot=PAY_IMG,
        communication_screenshot=COMM_IMG,
        note="Got phone call claiming digital arrest",
        channel="Phone call",
        scam_type="digital arrest"
    )

    # Invariant 1: Must be rejected, never LIKELY_SCAM or MOST_LIKELY_SCAM
    assert eval_res["is_accepted"] is False
    assert eval_res["trust_rank"] == "REJECTED"
    assert eval_res["trust_score"] <= 25.0

    # Invariant 2: Discrepancies must be recorded
    assert eval_res["payment_amount_match"] == "MISMATCH"
    assert eval_res["extracted_amount"] == 200.0

    inconsistencies = eval_res.get("inconsistencies", [])
    assert any("200.00" in inc for inc in inconsistencies)
    assert any("ABHiRam cs" in inc for inc in inconsistencies)
    assert any("Digital Arrest" in inc for inc in inconsistencies)


def test_evidence_analyzer_zeroes_score_on_dispute(db_session):
    """
    Evidence analyzer must zero out quality_score when amount mismatches or personal contact detected.
    """
    db = db_session
    ev_res = analyze_evidence(
        db=db,
        payment_screenshot=PAY_IMG,
        communication_screenshot=COMM_IMG,
        claimed_amount=400.0,
        reported_identifier_value="+919010902117",
        reported_identifier_type="phone",
        reported_scam_type="digital arrest"
    )

    assert ev_res.quality_score == 0.0
    assert ev_res.verification_status == "SUSPICIOUS_TAMPERED"
    assert ev_res.has_established_contact_history is True
    assert ev_res.saved_contact_name == "ABHiRam cs"
    assert ev_res.amount_match_status == "MISMATCH"
