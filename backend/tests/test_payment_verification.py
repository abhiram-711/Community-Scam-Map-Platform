from datetime import datetime, timezone
import pytest
from backend.app.trust_engine import TrustEngine
from backend.app.database import SessionLocal, init_db
from backend.app.models import Report

@pytest.fixture
def test_db():
    init_db()
    db = SessionLocal()
    yield db
    db.close()

def test_payment_amount_matching_bonus(test_db):
    """
    Test that uploading a payment screenshot with an amount MATCHING
    the entered amount_lost_inr gives a +1.0 trust score bonus.
    """
    engine = TrustEngine()
    test_target = "+919666600001"
    
    res = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value=test_target,
        reporter_id="r_test_pay_match_user",
        ip_prefix="103.1.5",
        amount_lost_inr=25000.0,
        payment_screenshot="data:image/png;filename=upi_receipt_25000.png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
        note="Paid via UPI" # < 30 chars
    )

    assert res["payment_amount_match"] == "MATCH"
    assert res["extracted_amount"] == 25000.0
    assert any("+1.0: Payment screenshot amount" in item for item in res["score_breakdown"])
    # Score components:
    # +2.5 (Screenshot present)
    # +1.0 (Amount match bonus)
    # +1.0 (Consistent payment amount)
    # Total = 4.5
    assert res["trust_score"] == 4.5
    assert res["is_accepted"] is True
    assert res["trust_rank"] == "LIKELY_SCAM"

def test_payment_amount_mismatch_penalty(test_db):
    """
    Test that uploading a payment screenshot where the receipt amount
    MISMATCHES the claimed amount incurs a -1.0 penalty.
    """
    engine = TrustEngine()
    test_target = "+919666600002"
    
    # Claimed amount is 50,000, but receipt shows 15,000
    res = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value=test_target,
        reporter_id="r_test_pay_mismatch_user",
        ip_prefix="103.1.6",
        amount_lost_inr=50000.0,
        payment_screenshot="data:image/png;filename=receipt_15000.png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
        note="Transferred" # < 30 chars
    )

    assert res["payment_amount_match"] == "MISMATCH"
    assert res["extracted_amount"] == 15000.0
    assert any("-1.0: Payment screenshot amount mismatch" in item for item in res["score_breakdown"])
    # Score components:
    # +2.5 (Screenshot present)
    # -1.0 (Amount mismatch penalty)
    # +1.0 (Consistent payment amount > 0)
    # Total = 2.5
    assert res["trust_score"] == 2.5
    assert res["is_accepted"] is True

def test_fresh_utr_bonus(test_db):
    """
    Test that a valid, fresh 12-digit UTR gives +1.5 bonus.
    """
    engine = TrustEngine()
    test_target = "+919666600003"
    fresh_utr = "771122334455"

    res = engine.evaluate_incoming_report(
        db=test_db,
        normalized_type="phone",
        normalized_value=test_target,
        reporter_id="r_fresh_utr_user",
        ip_prefix="103.1.7",
        amount_lost_inr=10000.0,
        payment_screenshot=f"data:image/png;filename=upi_receipt_10000_utr_{fresh_utr}.png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
        note="UPI Payment"
    )

    assert res["extracted_utr"] == fresh_utr
    assert any("+1.5: Valid unique 12-digit UTR confirmed and recorded" in item for item in res["score_breakdown"])
    # Score components:
    # +2.5 (Screenshot present)
    # +1.0 (Amount match)
    # +1.0 (Consistent payment amount > 0)
    # +1.5 (Valid fresh UTR)
    # Total = 6.0
    assert res["trust_score"] == 6.0

def test_stolen_reused_utr_reduction_across_all_categories(test_db):
    """
    Test that if a 12-digit UTR already exists in the database from an earlier report,
    any subsequent submission reusing that UTR gets slashed by -3.0 points.
    Verified across all 4 identifier categories: phone, upi, url, sender_id.
    """
    engine = TrustEngine()
    reused_utr = "889900112233"

    # 1. First legitimate report stores the UTR in DB
    now = datetime.now(timezone.utc)
    # Ensure prior report with this UTR is cleaned up if present
    test_db.query(Report).filter(Report.extracted_utr == reused_utr).delete()
    test_db.commit()

    first_report = Report(
        report_id=f"rep_orig_{reused_utr}",
        case_id="case_original_1",
        occurred_at=now,
        reported_at=now,
        reporter_id="reporter_legit_victim",
        ip_prefix="103.1.8",
        channel="Phone call",
        scam_type="digital-arrest",
        identifier_type="phone",
        identifier_value="+91 96666 00004",
        normalized_value="+919666600004",
        masked_display_value="+91 96666 •••••",
        pincode="560102",
        extracted_utr=reused_utr,
        amount_lost_inr=30000.0,
        is_accepted=True,
        trust_score=6.5,
        trust_rank="MOST_LIKELY_SCAM"
    )
    test_db.add(first_report)
    test_db.commit()

    # Verify across all 4 categories:
    categories_to_test = [
        ("phone", "+919666600099", "Another target phone"),
        ("upi", "scammer.collect@oksbi", "Target UPI handle"),
        ("url", "https://scam-banking-portal.net", "Target phishing URL"),
        ("sender_id", "VM-HDFCBK", "Target SMS Header")
    ]

    for norm_type, norm_value, label in categories_to_test:
        eval_res = engine.evaluate_incoming_report(
            db=test_db,
            normalized_type=norm_type,
            normalized_value=norm_value,
            reporter_id="reporter_malicious_or_duplicate",
            ip_prefix="103.2.9",
            amount_lost_inr=30000.0,
            payment_screenshot=f"data:image/png;filename=reused_receipt_30000_utr_{reused_utr}.png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
            note="Duplicate complaint"
        )

        assert eval_res["extracted_utr"] == reused_utr, f"Failed extracting UTR for {norm_type}"
        # Must contain -3.0 penalty for reused UTR
        assert any("-3.0: Reused UTR" in item for item in eval_res["score_breakdown"]), (
            f"Expected -3.0 reused UTR penalty for category {norm_type}, got breakdown: {eval_res['score_breakdown']}"
        )
