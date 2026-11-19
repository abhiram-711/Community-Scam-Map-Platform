"""
Report Submission Route: POST /reports
Processes incoming scam reports with strict normalization, trust evaluation, and privacy safeguards.
"""
import uuid
import re
from datetime import datetime, timezone
from dateutil import parser as date_parser
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Report, IdentifierSummary
from backend.app.schemas import ReportCreate, ReportResponse
from backend.app.normalization import (
    normalize_identifier,
    mask_identifier,
    NormalizationError
)
from backend.app.geo_areas import get_area_by_pincode
from backend.app.trust_engine import trust_engine

router = APIRouter(tags=["Reports"])

# Simple in-memory rate-limiting tracking: reporter_id -> list of timestamps
_REPORTER_RATE_LOG = {}

def check_rate_limit(reporter_id: str, max_requests: int = 15, window_seconds: int = 60):
    now = datetime.now(timezone.utc)
    timestamps = _REPORTER_RATE_LOG.get(reporter_id, [])
    # Filter within window
    recent = [t for t in timestamps if (now - t).total_seconds() < window_seconds]
    if len(recent) >= max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"error": "Rate limit exceeded. Please slow down."}
        )
    recent.append(now)
    _REPORTER_RATE_LOG[reporter_id] = recent

@router.post("/reports", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def submit_report(payload: ReportCreate, db: Session = Depends(get_db)):
    # 1. Rate limiting check
    check_rate_limit(payload.reporter_id)

    # 2. Validate pincode
    clean_pin = re.sub(r"[^\d]", "", str(payload.pincode or ""))
    if len(clean_pin) != 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": f"Invalid PIN code: {payload.pincode}. Must be a valid 6-digit Indian PIN code."}
        )
    area_info = get_area_by_pincode(clean_pin)
    locality = payload.locality or (area_info["area"] if area_info else None)
    city = payload.city or (area_info["city"] if area_info else None)

    # 3. Validate timestamp
    try:
        occurred_at = date_parser.isoparse(payload.occurred_at)
        if occurred_at.tzinfo is None:
            occurred_at = occurred_at.replace(tzinfo=timezone.utc)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": f"Invalid occurred_at timestamp format: {e}"}
        )

    reported_at = datetime.now(timezone.utc)
    if payload.reported_at:
        try:
            reported_at = date_parser.isoparse(payload.reported_at)
            if reported_at.tzinfo is None:
                reported_at = reported_at.replace(tzinfo=timezone.utc)
        except Exception:
            pass

    # 4. Normalize and validate identifier
    try:
        norm_type, norm_value = normalize_identifier(
            payload.identifier_type, payload.identifier_value
        )
    except NormalizationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": str(e)}
        )

    # 5. Generate identifiers
    report_id = payload.report_id or f"rep_{uuid.uuid4().hex[:12]}"
    case_id = f"case_{norm_type}_{abs(hash(norm_value)) % 100000000}"

    # 6. Evaluate trust signals
    has_any_screenshot = bool(payload.has_screenshot or payload.payment_screenshot or payload.communication_screenshot)
    trust_eval = trust_engine.evaluate_incoming_report(
        db=db,
        normalized_type=norm_type,
        normalized_value=norm_value,
        reporter_id=payload.reporter_id,
        ip_prefix=payload.ip_prefix,
        amount_lost_inr=float(payload.amount_lost_inr or 0.0),
        payment_screenshot=payload.payment_screenshot,
        communication_screenshot=payload.communication_screenshot,
        note=payload.note,
        channel=payload.channel,
        scam_type=payload.scam_type
    )

    # 7. Check existing reports for display masking
    existing_reports = db.query(Report).filter(
        Report.normalized_value == norm_value
    ).all()
    accepted_reporters = {
        r.reporter_id
        for r in existing_reports
        if r.is_accepted
    }
    if trust_eval["is_accepted"]:
        accepted_reporters.add(payload.reporter_id)
    distinct_reporters_count = len(accepted_reporters)
    masked_val = mask_identifier(norm_type, norm_value, distinct_reporters_count)

    # Sanitize note (strip script tags, truncate excessive length)
    clean_note = re.sub(r"<[^>]*>", "", payload.note or "").strip()[:500]

    # 8. Create and persist Report record
    new_report = Report(
        report_id=report_id,
        case_id=case_id,
        occurred_at=occurred_at,
        reported_at=reported_at,
        reporter_id=payload.reporter_id,
        ip_prefix=payload.ip_prefix,
        channel=payload.channel,
        scam_type=payload.scam_type,
        identifier_type=norm_type,
        identifier_value=payload.identifier_value,
        normalized_value=norm_value,
        masked_display_value=masked_val,
        pincode=clean_pin,
        locality=locality,
        city=city,
        note=clean_note,
        has_screenshot=has_any_screenshot,
        payment_screenshot=payload.payment_screenshot,
        communication_screenshot=payload.communication_screenshot,
        extracted_utr=trust_eval.get("extracted_utr"),
        amount_lost_inr=float(payload.amount_lost_inr or 0.0),
        is_accepted=trust_eval["is_accepted"],
        is_merged=trust_eval["is_merged"],
        trust_score=trust_eval["trust_score"],
        trust_rank=trust_eval["trust_rank"],
        trust_reason=trust_eval["trust_reason"],
        trust_details=" | ".join(trust_eval.get("score_breakdown", [])),
        credibility_score=trust_eval.get("credibility_score", 50.0),
        abuse_risk_score=trust_eval.get("abuse_risk_score", 0.0),
        confidence_level=trust_eval.get("confidence_level", "LOW"),
        assessment=trust_eval.get("internal_assessment", "LOW_CONFIDENCE"),
        reason_codes=",".join(trust_eval.get("reason_codes", [])),
        evidence_quality_score=trust_eval.get("evidence_quality_score", 0.0),
        nlp_detected_category=trust_eval.get("nlp_detected_category")
    )
    db.add(new_report)
    db.commit()

    # 9. Update IdentifierSummary
    summary_verdict = trust_engine.compute_identifier_verdict(db, norm_type, norm_value)
    summary = db.query(IdentifierSummary).filter(
        IdentifierSummary.normalized_value == norm_value
    ).first()
    
    if not summary:
        summary = IdentifierSummary(
            identifier_type=norm_type,
            normalized_value=norm_value,
            case_id=case_id,
            raw_report_count=summary_verdict["raw_report_count"],
            accepted_report_count=summary_verdict["accepted_report_count"],
            distinct_reporters=summary_verdict["distinct_reporters"],
            first_seen=occurred_at,
            last_seen=occurred_at,
            primary_scam_type=summary_verdict["primary_scam_type"],
            verdict=summary_verdict["verdict"],
            trust_rank=summary_verdict.get("rank", "UNVERIFIED"),
            user_facing_verdict=summary_verdict.get("user_facing_verdict", "Unverified"),
            confidence_score=summary_verdict["confidence_score"],
            is_challenged=summary_verdict["is_challenged"],
            active_challenge_id=summary_verdict["challenge_id"],
            is_verified_business=summary_verdict["is_verified"],
            verified_business_name=summary_verdict["business_name"],
            independence_score=summary_verdict.get("independence_score", 1.0),
            coordinated_abuse_detected=summary_verdict.get("coordinated_abuse_detected", False),
            internal_assessment=summary_verdict.get("internal_assessment", "LOW_CONFIDENCE")
        )
        db.add(summary)
    else:
        summary.raw_report_count = summary_verdict["raw_report_count"]
        summary.accepted_report_count = summary_verdict["accepted_report_count"]
        summary.distinct_reporters = summary_verdict["distinct_reporters"]
        summary.last_seen = occurred_at
        summary.primary_scam_type = summary_verdict["primary_scam_type"]
        summary.verdict = summary_verdict["verdict"]
        summary.trust_rank = summary_verdict.get("rank", "UNVERIFIED")
        summary.user_facing_verdict = summary_verdict.get("user_facing_verdict", "Unverified")
        summary.confidence_score = summary_verdict["confidence_score"]
        summary.is_challenged = summary_verdict["is_challenged"]
        summary.active_challenge_id = summary_verdict["challenge_id"]
        summary.independence_score = summary_verdict.get("independence_score", 1.0)
        summary.coordinated_abuse_detected = summary_verdict.get("coordinated_abuse_detected", False)
        summary.internal_assessment = summary_verdict.get("internal_assessment", "LOW_CONFIDENCE")

    db.commit()

    return ReportResponse(
        report_id=report_id,
        case_id=case_id,
        merged=trust_eval["is_merged"],
        credibility_score=trust_eval.get("credibility_score", 50.0),
        abuse_risk_score=trust_eval.get("abuse_risk_score", 0.0),
        assessment=trust_eval.get("internal_assessment", "LOW_CONFIDENCE"),
        confidence_level=trust_eval.get("confidence_level", "LOW"),
        trust_rank=trust_eval.get("trust_rank", "UNVERIFIED"),
        reason_codes=trust_eval.get("reason_codes", []),
        inconsistencies=trust_eval.get("verification_data", {}).get("inconsistencies", []),
        evidence_quality_score=trust_eval.get("evidence_quality_score", 0.0)
    )
