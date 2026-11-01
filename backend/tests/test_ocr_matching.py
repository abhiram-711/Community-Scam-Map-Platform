"""
Unit and Integration Tests for Windows Native OCR and Screenshot Evidence Matching.
Tests real OCR pixel text extraction, call log phone matching, payment receipt amount cross-checking,
and duplicate UTR detection.
"""
import os
import pytest
from datetime import datetime, timezone
from backend.app.database import SessionLocal, init_db
from backend.app.models import Report
from backend.app.routes.ocr import analyze_screenshot, OCRAnalyzeRequest

TEST_IMAGE_PATH = os.path.abspath(r"C:\Users\abhir\.gemini\antigravity\brain\2a9acbdb-3824-4240-8278-595ad9eaca3d\scratch\test_receipt.png")

@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    db = SessionLocal()
    # Clean up test reports
    db.query(Report).filter(Report.report_id.like("test_ocr_%")).delete()
    db.commit()
    yield db
    db.query(Report).filter(Report.report_id.like("test_ocr_%")).delete()
    db.commit()
    db.close()


def test_ocr_extracts_real_text_from_image(setup_db):
    db = setup_db
    req = OCRAnalyzeRequest(
        image_data=TEST_IMAGE_PATH,
        evidence_type="payment",
        claimed_amount=4500.0,
        identifier_type="phone",
        identifier_value="+919876543210"
    )
    res = analyze_screenshot(req, db=db)
    assert res.success is True
    assert "9876543210" in res.phones
    assert 4500.0 in res.amounts
    assert "403212345678" in res.utrs
    assert "HDFCBK" in res.sender_ids


def test_ocr_payment_amount_match(setup_db):
    db = setup_db
    req = OCRAnalyzeRequest(
        image_data=TEST_IMAGE_PATH,
        evidence_type="payment",
        claimed_amount=4500.0,
        identifier_type="phone",
        identifier_value="+919876543210"
    )
    res = analyze_screenshot(req, db=db)
    assert res.amount_match["status"] == "MATCH"
    assert res.amount_match["score_impact"] == 1.0
    assert res.amount_match["detected"] == 4500.0


def test_ocr_payment_amount_mismatch(setup_db):
    db = setup_db
    req = OCRAnalyzeRequest(
        image_data=TEST_IMAGE_PATH,
        evidence_type="payment",
        claimed_amount=1200.0,
        identifier_type="phone",
        identifier_value="+919876543210"
    )
    res = analyze_screenshot(req, db=db)
    assert res.amount_match["status"] == "MISMATCH"
    assert res.amount_match["score_impact"] == -1.0


def test_ocr_valid_unique_utr(setup_db):
    db = setup_db
    req = OCRAnalyzeRequest(
        image_data=TEST_IMAGE_PATH,
        evidence_type="payment",
        claimed_amount=4500.0,
        identifier_type="phone",
        identifier_value="+919876543210"
    )
    res = analyze_screenshot(req, db=db)
    assert res.utr_status["detected_utr"] == "403212345678"
    assert res.utr_status["is_valid_format"] is True
    assert res.utr_status["is_duplicate"] is False
    assert res.utr_status["score_impact"] == 1.5


def test_ocr_duplicate_utr_detection(setup_db):
    db = setup_db
    # Insert existing report with this UTR
    prior = Report(
        report_id="test_ocr_prior_rep",
        case_id="case_001",
        occurred_at=datetime.now(timezone.utc),
        reporter_id="r_other_user",
        ip_prefix="103.21.58",
        channel="UPI",
        scam_type="fake-upi",
        identifier_type="phone",
        identifier_value="+919876543210",
        normalized_value="+919876543210",
        masked_display_value="+91 98765*****",
        pincode="560001",
        extracted_utr="403212345678"
    )
    db.add(prior)
    db.commit()

    req = OCRAnalyzeRequest(
        image_data=TEST_IMAGE_PATH,
        evidence_type="payment",
        claimed_amount=4500.0,
        identifier_type="phone",
        identifier_value="+919876543210"
    )
    res = analyze_screenshot(req, db=db)
    assert res.utr_status["detected_utr"] == "403212345678"
    assert res.utr_status["is_duplicate"] is True
    assert res.utr_status["prior_report_id"] == "test_ocr_prior_rep"
    assert res.utr_status["score_impact"] == -3.0


def test_ocr_call_log_phone_match(setup_db):
    db = setup_db
    req = OCRAnalyzeRequest(
        image_data=TEST_IMAGE_PATH,
        evidence_type="communication",
        claimed_amount=0.0,
        identifier_type="phone",
        identifier_value="+91 98765 43210"
    )
    res = analyze_screenshot(req, db=db)
    assert res.phone_match["status"] == "MATCH"
    assert res.phone_match["score_impact"] == 1.0


def test_ocr_call_log_phone_mismatch(setup_db):
    db = setup_db
    req = OCRAnalyzeRequest(
        image_data=TEST_IMAGE_PATH,
        evidence_type="communication",
        claimed_amount=0.0,
        identifier_type="phone",
        identifier_value="+91 91234 56789"
    )
    res = analyze_screenshot(req, db=db)
    assert res.phone_match["status"] == "MISMATCH"
    assert res.phone_match["score_impact"] == -1.0


def test_ocr_sms_sender_match(setup_db):
    db = setup_db
    req = OCRAnalyzeRequest(
        image_data=TEST_IMAGE_PATH,
        evidence_type="communication",
        claimed_amount=0.0,
        identifier_type="sms_sender",
        identifier_value="VM-HDFCBK"
    )
    res = analyze_screenshot(req, db=db)
    assert res.phone_match["status"] == "MATCH"
    assert res.phone_match["score_impact"] == 1.0
