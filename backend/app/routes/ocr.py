"""
OCR Analysis API endpoint.
Provides real-time screenshot scanning for Call Logs, Payment Receipts, and SMS Proofs.
Cross-references detected phone numbers, monetary amounts, and UPI UTRs against user inputs and database records.
"""
import re
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Report
from backend.app.ocr_service import analyze_image_evidence

router = APIRouter(prefix="/ocr", tags=["OCR"])

class OCRAnalyzeRequest(BaseModel):
    image_data: str
    evidence_type: Optional[str] = "payment"  # "payment" | "communication"
    claimed_amount: Optional[float] = 0.0
    identifier_type: Optional[str] = "phone"  # "phone" | "upi_id" | "bank_account" | "url" | "sms_sender"
    identifier_value: Optional[str] = ""

class OCRAnalyzeResponse(BaseModel):
    success: bool
    ocr_text: str
    lines: List[str]
    phones: List[str]
    sender_ids: List[str]
    amounts: List[float]
    utrs: List[str]
    amount_match: Dict[str, Any]
    phone_match: Dict[str, Any]
    utr_status: Dict[str, Any]
    error: Optional[str] = None


@router.post("/analyze", response_model=OCRAnalyzeResponse)
def analyze_screenshot(payload: OCRAnalyzeRequest, db: Session = Depends(get_db)):
    """
    Extracts text and structured entities from uploaded screenshot evidence.
    Cross-checks amount, phone, and UTR uniqueness against database.
    """
    if not payload.image_data or len(payload.image_data.strip()) < 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "Invalid or missing image data."}
        )

    # 1. Run Native OCR
    analysis = analyze_image_evidence(payload.image_data)
    ocr_text = analysis.get("ocr_text", "")
    lines = analysis.get("lines", [])
    phones = analysis.get("phones", [])
    sender_ids = analysis.get("sender_ids", [])
    amounts = analysis.get("amounts", [])
    utrs = analysis.get("utrs", [])

    # 2. Evaluate Amount Match
    claimed = float(payload.claimed_amount or 0.0)
    amount_match_res: Dict[str, Any] = {
        "status": "NOT_APPLICABLE",
        "detected": amounts[0] if amounts else None,
        "claimed": claimed,
        "score_impact": 0.0,
        "message": ""
    }

    if claimed > 0:
        if amounts:
            matched_amt = None
            for a in amounts:
                if abs(a - claimed) < 1.0:
                    matched_amt = a
                    break

            if matched_amt is not None:
                amount_match_res = {
                    "status": "MATCH",
                    "detected": matched_amt,
                    "claimed": claimed,
                    "score_impact": 1.0,
                    "message": f"Verified: Receipt amount (₹{matched_amt:,.2f}) matches claimed amount! (+1.0 Trust Score)"
                }
            else:
                detected_val = amounts[0]
                amount_match_res = {
                    "status": "MISMATCH",
                    "detected": detected_val,
                    "claimed": claimed,
                    "score_impact": -1.0,
                    "message": f"Mismatch: Receipt shows ₹{detected_val:,.2f}, but you entered ₹{claimed:,.2f}. (-1.0 Score Penalty)"
                }
        else:
            amount_match_res = {
                "status": "NOT_FOUND",
                "detected": None,
                "claimed": claimed,
                "score_impact": 0.0,
                "message": "Scanned receipt: Could not detect clear monetary amount in image."
            }

    # 3. Evaluate Phone / Sender ID Match
    id_type = (payload.identifier_type or "phone").lower()
    id_val = str(payload.identifier_value or "").strip()
    phone_match_res: Dict[str, Any] = {
        "status": "NOT_APPLICABLE",
        "detected": None,
        "reported": id_val,
        "score_impact": 0.0,
        "message": ""
    }

    if id_type == "phone" and id_val:
        # Clean reported phone to 10 digits
        clean_reported = re.sub(r"\D", "", id_val)
        if len(clean_reported) == 12 and clean_reported.startswith("91"):
            clean_reported = clean_reported[2:]
        elif len(clean_reported) == 11 and clean_reported.startswith("0"):
            clean_reported = clean_reported[1:]

        if phones:
            matched_p = None
            for p in phones:
                clean_p = re.sub(r"\D", "", p)[-10:]
                if clean_p == clean_reported:
                    matched_p = p
                    break

            call_ctx = analysis.get("call_log_context", {})
            if matched_p:
                if call_ctx.get("is_established_personal_contact"):
                    phone_match_res = {
                        "status": "PERSONAL_DISPUTE",
                        "detected": f"+91 {matched_p}",
                        "reported": id_val,
                        "score_impact": -4.0,
                        "message": f"⚠️ Discrepancy Flagged: {call_ctx.get('established_contact_reason')}"
                    }
                else:
                    phone_match_res = {
                        "status": "MATCH",
                        "detected": f"+91 {matched_p}",
                        "reported": id_val,
                        "score_impact": 1.0,
                        "message": f"Verified: Call log phone ({matched_p}) matches reported scammer phone! (+1.0 Trust Score)"
                    }
            else:
                detected_phone = phones[0]
                phone_match_res = {
                    "status": "MISMATCH",
                    "detected": f"+91 {detected_phone}",
                    "reported": id_val,
                    "score_impact": -1.0,
                    "message": f"Mismatch: Call log image displays +91 {detected_phone}, which does not match reported number {id_val}. (-1.0 Penalty)"
                }
        else:
            phone_match_res = {
                "status": "NOT_FOUND",
                "detected": None,
                "reported": id_val,
                "score_impact": 0.0,
                "message": "Scanned call log: No clear phone number detected in image."
            }

    elif id_type == "sms_sender" and id_val:
        clean_reported_sender = re.sub(r"^[A-Za-z]{2}-", "", id_val).upper()
        if sender_ids:
            if clean_reported_sender in sender_ids:
                phone_match_res = {
                    "status": "MATCH",
                    "detected": clean_reported_sender,
                    "reported": id_val,
                    "score_impact": 1.0,
                    "message": f"Verified: SMS header ({clean_reported_sender}) matches reported sender code! (+1.0 Trust Score)"
                }
            else:
                phone_match_res = {
                    "status": "MISMATCH",
                    "detected": sender_ids[0],
                    "reported": id_val,
                    "score_impact": -1.0,
                    "message": f"Mismatch: SMS proof shows {sender_ids[0]}, which does not match {id_val}. (-1.0 Penalty)"
                }

    # 4. Evaluate UTR Uniqueness, Julian Date, and Integrity
    detected_utr = utrs[0] if utrs else None
    utr_res: Dict[str, Any] = {
        "detected_utr": detected_utr,
        "is_valid_format": bool(detected_utr and len(detected_utr) == 12 and detected_utr.isdigit()),
        "is_duplicate": False,
        "prior_report_id": None,
        "score_impact": 0.0,
        "message": ""
    }

    if detected_utr:
        if re.match(r"^[0-9]{12}$", detected_utr):
            # Check for existing report with this UTR in database
            prior_report = db.query(Report).filter(Report.extracted_utr == detected_utr).first()
            if prior_report:
                utr_res["is_duplicate"] = True
                utr_res["prior_report_id"] = prior_report.report_id
                utr_res["score_impact"] = -3.0
                utr_res["message"] = f"Reused UTR Detected! UTR {detected_utr} was already submitted in earlier report {prior_report.report_id}. Duplicate receipt reuse penalized (-3.0 Score)."
            else:
                utr_res["score_impact"] = 1.5
                julian_str = detected_utr[1:4]
                julian_day = int(julian_str)
                if julian_day < 1 or julian_day > 366:
                    utr_res["message"] = f"12-digit UTR Detected: {detected_utr} (Note: Atypical Julian day {julian_str} flagged for inspection)."
                else:
                    utr_res["message"] = f"Valid 12-digit Banking UTR Detected: {detected_utr} (Julian day {julian_str} verified). (+1.5 Trust Score)"
        else:
            utr_res["score_impact"] = -2.5
            utr_res["message"] = f"Invalid UTR format: {detected_utr} (must be exactly 12 digits)."

    return OCRAnalyzeResponse(
        success=analysis.get("success", False),
        ocr_text=ocr_text,
        lines=lines,
        phones=phones,
        sender_ids=sender_ids,
        amounts=amounts,
        utrs=utrs,
        amount_match=amount_match_res,
        phone_match=phone_match_res,
        utr_status=utr_res,
        error=analysis.get("error")
    )
