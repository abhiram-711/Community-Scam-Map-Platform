"""
Identifier Lookup Route: GET /lookup
Checks phone, UPI, URL, or SMS sender ID.
Answers in under 500ms with strict privacy masking, evidence list, and explainable verdict.
"""
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Report
from backend.app.schemas import LookupResponse, EvidenceItem
from backend.app.normalization import (
    normalize_identifier,
    mask_identifier,
    NormalizationError
)
from backend.app.trust_engine import trust_engine

router = APIRouter(tags=["Lookup"])

@router.get("/lookup", response_model=LookupResponse)
def lookup_identifier(
    type: str = Query(..., description="phone, upi, url, sender_id"),
    value: str = Query(..., description="The identifier value to lookup"),
    db: Session = Depends(get_db)
):
    # 1. Normalize identifier
    try:
        norm_type, norm_value = normalize_identifier(type, value)
    except NormalizationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": str(e)}
        )

    # 2. Check trust engine verdict & business status
    verdict_info = trust_engine.compute_identifier_verdict(db, norm_type, norm_value)
    
    # 3. Retrieve accepted reports for evidence
    reports = db.query(Report).filter(
        Report.normalized_value == norm_value,
        Report.is_accepted == True
    ).order_by(Report.occurred_at.desc()).all()

    distinct_count = verdict_info["distinct_reporters"]
    
    # 4. Compute privacy-masked display value
    display_val = mask_identifier(norm_type, norm_value, distinct_count)

    # 5. Extract privacy-safe evidence (NO reporter ID, NO IP, NO private note)
    evidence_list = []
    first_seen_str = None
    last_seen_str = None
    
    if reports:
        # Sort chronologically for first/last seen with timezone-safe comparator
        def _get_sort_time(r):
            if not r.occurred_at:
                return datetime.min.replace(tzinfo=timezone.utc)
            if r.occurred_at.tzinfo is None:
                return r.occurred_at.replace(tzinfo=timezone.utc)
            return r.occurred_at

        sorted_reports = sorted(reports, key=_get_sort_time)
        first_seen_str = sorted_reports[0].occurred_at.isoformat()
        last_seen_str = sorted_reports[-1].occurred_at.isoformat()
        
        for r in reports[:10]: # Return up to 10 recent evidence points
            evidence_list.append(EvidenceItem(
                occurred_at=r.occurred_at.isoformat(),
                channel=r.channel,
                scam_type=r.scam_type,
                pincode=r.pincode
            ))

    # Advice recommendations based on verdict
    safety_advice = "No suspicious reports found for this identifier. Still remain vigilant."
    if verdict_info["verdict"] == "KNOWN_SCAM":
        safety_advice = "DO NOT transfer funds, share OTPs, or install apps. Multiple independent reports confirm scam patterns."
    elif verdict_info["verdict"] == "SUSPICIOUS":
        safety_advice = "Proceed with extreme caution. This identifier has unverified or disputed suspicious reports."
    elif verdict_info["verdict"] == "VERIFIED_BUSINESS":
        safety_advice = f"Verified official channel: {verdict_info.get('business_name') or 'Recognized Organization'}."

    return LookupResponse(
        verdict=verdict_info["verdict"],
        rank=verdict_info.get("rank"),
        user_facing_verdict=verdict_info.get("user_facing_verdict"),
        report_count=verdict_info["accepted_report_count"],
        distinct_reporters=distinct_count,
        first_seen=first_seen_str,
        last_seen=last_seen_str,
        scam_type=verdict_info["primary_scam_type"],
        display_value=display_val,
        evidence=evidence_list,
        challenged=verdict_info["is_challenged"],
        entity_name=verdict_info.get("business_name"),
        confidence_score=verdict_info.get("confidence_score"),
        safety_advice=safety_advice
    )
