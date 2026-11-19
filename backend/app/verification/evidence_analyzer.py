"""
Evidence Analysis Module.
Examines uploaded transaction receipts, call logs, SMS proofs, URLs, and descriptions.
Checks for cross-field consistency, OCR matching, duplicate UTR/receipt reuse,
and suspicious inconsistencies.
"""
import re
import hashlib
import logging
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field
from sqlalchemy.orm import Session

from backend.app.models import Report
from backend.app.ocr_service import analyze_image_evidence

logger = logging.getLogger(__name__)

@dataclass
class EvidenceAnalysisResult:
    has_evidence: bool
    evidence_types_present: List[str] = field(default_factory=list)
    quality_score: float = 0.0  # 0.0 to 30.0
    extracted_utr: Optional[str] = None
    is_utr_valid_format: bool = False
    is_utr_reused: bool = False
    reused_prior_report_id: Optional[str] = None
    extracted_amount: Optional[float] = None
    amount_match_status: str = "NO_RECEIPT"  # MATCH, MISMATCH, INCONCLUSIVE, NO_RECEIPT
    call_log_match_status: str = "NO_CALL_LOG"  # MATCH, MISMATCH, INCONCLUSIVE, NO_CALL_LOG
    extracted_phone: Optional[str] = None
    has_established_contact_history: bool = False
    saved_contact_name: Optional[str] = None
    call_log_context: Optional[Dict[str, Any]] = None
    inconsistencies: List[str] = field(default_factory=list)
    verification_status: str = "UNVERIFIED"  # CORROBORATED, UNVERIFIED, SUSPICIOUS_TAMPERED
    is_neutral_no_evidence: bool = False

SPOOF_APP_INDICATORS = [
    "fakepay", "spoofpay", "fake transaction", "prank payment",
    "demo payment", "payment simulator", "spoof app", "test transaction"
]

def validate_banking_utr(utr: Optional[str]) -> Tuple[bool, Optional[str]]:
    """
    Validates standard 12-digit NPCI Banking UTR structure:
    Format: YDDDXXXXXXXX
    - Y: Year digit (0-9)
    - DDD: Julian day of the year (001 to 366)
    - XXXXXXXX: 8 numeric sequence digits
    Returns (is_valid, error_reason)
    """
    if not utr or not re.match(r"^[0-9]{12}$", utr):
        return False, "UTR must be exactly 12 numeric digits."
    
    julian_day_str = utr[1:4]
    julian_day = int(julian_day_str)
    if julian_day < 1 or julian_day > 366:
        return False, f"Impossible Julian day ({julian_day_str}) in 12-digit UTR - indicates counterfeit or spoof app generator."
        
    return True, None

def compute_evidence_hash(evidence_str: Optional[str]) -> Optional[str]:
    """Generates a cryptographic SHA-256 fingerprint of the uploaded screenshot or proof string."""
    if not evidence_str or len(evidence_str.strip()) < 30:
        return None
    clean = evidence_str.strip()
    return hashlib.sha256(clean.encode('utf-8')).hexdigest()

def analyze_evidence(
    db: Session,
    payment_screenshot: Optional[str],
    communication_screenshot: Optional[str],
    claimed_amount: float,
    reported_identifier_value: str,
    reported_identifier_type: str,
    reported_scam_type: str,
    note: Optional[str] = None,
    current_reporter_id: Optional[str] = None,
    current_report_id: Optional[str] = None
) -> EvidenceAnalysisResult:
    """
    Performs forensic and cross-field analysis of evidence:
    - Extracts 12-digit banking UTR and checks for cross-case/cross-reporter duplicate reuse.
    - Validates OCR extracted amount against claimed amount.
    - Validates call log / SMS screenshot phone numbers against reported identifier.
    - Evaluates evidence type compatibility with complaint category.
    - Returns EvidenceAnalysisResult with explainable quality score (0.0 to 30.0).
    """
    has_payment = bool(payment_screenshot and len(payment_screenshot.strip()) > 20)
    has_comm = bool(communication_screenshot and len(communication_screenshot.strip()) > 20)
    has_any = has_payment or has_comm

    evidence_types_present = []
    if has_payment:
        evidence_types_present.append("payment_receipt")
    if has_comm:
        evidence_types_present.append("communication_log")
    if note and len(note.strip()) >= 20:
        evidence_types_present.append("written_narrative")

    # If no screenshot evidence is attached
    if not has_any:
        return EvidenceAnalysisResult(
            has_evidence=False,
            evidence_types_present=evidence_types_present,
            quality_score=0.0,
            is_neutral_no_evidence=True,
            verification_status="UNVERIFIED",
            inconsistencies=[]
        )

    # 1. Forensic OCR on uploaded dual screenshots
    inconsistencies = []
    extracted_utr = None
    extracted_amount = None
    amount_match_status = "INCONCLUSIVE"
    call_log_match_status = "INCONCLUSIVE"
    extracted_phone = None

    # Search for 12-digit UTR in screenshots, metadata, and note
    combined_raw = f"{payment_screenshot or ''} {communication_screenshot or ''} {note or ''}"
    utr_match = re.search(r"\b([0-9]{12})\b", combined_raw)
    if utr_match:
        extracted_utr = utr_match.group(1)

    # A. Process Payment Screenshot
    if has_payment:
        pay_data = str(payment_screenshot or "")
        pay_analysis = analyze_image_evidence(pay_data)
        detected_amounts = pay_analysis.get("amounts", [])
        detected_utrs = pay_analysis.get("utrs", [])

        if detected_utrs and not extracted_utr:
            extracted_utr = detected_utrs[0]

        if detected_amounts and claimed_amount > 0:
            matched_amt = None
            for a in detected_amounts:
                if abs(a - claimed_amount) < 1.0:
                    matched_amt = a
                    break
            if matched_amt is not None:
                extracted_amount = matched_amt
                amount_match_status = "MATCH"
            else:
                extracted_amount = detected_amounts[0]
                amount_match_status = "MISMATCH"
                inconsistencies.append(
                    f"Payment screenshot shows ₹{extracted_amount:,.2f}, differing from claimed ₹{claimed_amount:,.2f}"
                )
        elif detected_amounts and claimed_amount == 0:
            extracted_amount = detected_amounts[0]
            amount_match_status = "MISMATCH"
            inconsistencies.append(
                f"Payment receipt attached with ₹{extracted_amount:,.2f}, but report claims ₹0 lost."
            )
    else:
        amount_match_status = "NO_RECEIPT"

    # B. Process Communication / Call Log Screenshot
    has_established_contact_history = False
    saved_contact_name = None
    call_log_context = None

    if has_comm:
        comm_data = str(communication_screenshot or "")
        comm_analysis = analyze_image_evidence(comm_data)
        detected_phones = comm_analysis.get("phones", [])
        detected_senders = comm_analysis.get("sender_ids", [])
        call_log_context = comm_analysis.get("call_log_context", {})

        if call_log_context.get("is_established_personal_contact"):
            has_established_contact_history = True
            saved_contact_name = call_log_context.get("saved_contact_name")
            if call_log_context.get("established_contact_reason"):
                inconsistencies.append(call_log_context["established_contact_reason"])

        if reported_identifier_type == "phone":
            reported_clean = re.sub(r"\D", "", str(reported_identifier_value))
            if len(reported_clean) == 12 and reported_clean.startswith("91"):
                reported_clean = reported_clean[2:]
            elif len(reported_clean) == 11 and reported_clean.startswith("0"):
                reported_clean = reported_clean[1:]

            matched_p = None
            for p in detected_phones:
                clean_p = re.sub(r"\D", "", p)[-10:]
                if clean_p == reported_clean:
                    matched_p = p
                    break

            if matched_p:
                call_log_match_status = "MATCH"
                extracted_phone = matched_p
            elif detected_phones:
                call_log_match_status = "MISMATCH"
                extracted_phone = detected_phones[0]
                inconsistencies.append(
                    f"Call log shows phone {extracted_phone}, differing from reported {reported_identifier_value}"
                )
        elif reported_identifier_type == "sender_id":
            clean_reported_sender = re.sub(r"^[A-Za-z]{2}-", "", str(reported_identifier_value)).upper()
            if clean_reported_sender in detected_senders:
                call_log_match_status = "MATCH"
                extracted_phone = clean_reported_sender
            elif detected_senders:
                call_log_match_status = "MISMATCH"
                extracted_phone = detected_senders[0]
                inconsistencies.append(
                    f"SMS header shows {extracted_phone}, differing from reported {clean_reported_sender}"
                )
    else:
        call_log_match_status = "NO_CALL_LOG"

    # Check typology vs amount contradiction (e.g. Digital Arrest with micro-amounts)
    clean_scam_type = (reported_scam_type or "").lower().replace("-", " ").replace("_", " ")
    if "digital arrest" in clean_scam_type:
        test_amt = claimed_amount or (extracted_amount or 0.0)
        if 0 < test_amt < 1000:
            inconsistencies.append(
                f"Typology contradiction: Claimed loss of ₹{test_amt:,.2f} is implausible for organized Digital Arrest extortion, indicating an interpersonal dispute."
            )

    # C. Validate UTR (12-Digit Structure + Julian Date 001-366) and Check for Reused / Stolen Receipts
    is_utr_valid = False
    is_utr_reused = False
    reused_prior_report_id = None

    is_12_digits = bool(extracted_utr and re.match(r"^[0-9]{12}$", extracted_utr))
    if is_12_digits:
        is_utr_valid = True
        julian_str = extracted_utr[1:4]
        julian_day = int(julian_str)
        if julian_day < 1 or julian_day > 366:
            inconsistencies.append(
                f"12-digit reference {extracted_utr} has an atypical Julian day ({julian_str}) - flagged for spoof inspection"
            )

    if is_12_digits and db:
        query = db.query(Report).filter(Report.extracted_utr == extracted_utr)
        if current_report_id:
            query = query.filter(Report.report_id != current_report_id)
        prior_report = query.first()

        if prior_report:
            # If submitted by a different reporter or against a different identifier -> STOLEN / REUSED RECEIPT!
            if (current_reporter_id and prior_report.reporter_id != current_reporter_id) or \
               (prior_report.identifier_value != reported_identifier_value):
                is_utr_reused = True
                reused_prior_report_id = prior_report.report_id
                inconsistencies.append(
                    f"12-digit UTR {extracted_utr} was previously recorded in report {prior_report.report_id} (reused receipt detected)"
                )

    # D. Check for Duplicate Image Hash / Base64 Screenshot Collision across database
    if has_payment and db:
        dup_query = db.query(Report).filter(Report.payment_screenshot == payment_screenshot)
        if current_report_id:
            dup_query = dup_query.filter(Report.report_id != current_report_id)
        prior_img_report = dup_query.first()
        if prior_img_report and (
            (current_reporter_id and prior_img_report.reporter_id != current_reporter_id) or
            (prior_img_report.identifier_value != reported_identifier_value)
        ):
            is_utr_reused = True
            inconsistencies.append(
                f"Payment screenshot matches an earlier image submitted in report {prior_img_report.report_id} (duplicate evidence recycling detected)"
            )

    # E. Check for Known Spoof App Signatures in Evidence Text
    combined_evidence_lower = (f"{payment_screenshot or ''} {communication_screenshot or ''}").lower()
    for spoof_word in SPOOF_APP_INDICATORS:
        if spoof_word in combined_evidence_lower:
            inconsistencies.append(f"Detected counterfeit payment generator signature: '{spoof_word}'")
            is_utr_valid = False
            break

    # 2. Compute Evidence Quality Score (0.0 to 30.0)
    score = 0.0

    # Strict penalty: If receipt amount mismatches or established personal contact is detected,
    # the evidence is fraudulent, exaggerated, or reflects a personal grudge. Score must be ZERO.
    is_discredited_evidence = (
        is_utr_reused or 
        amount_match_status == "MISMATCH" or 
        has_established_contact_history
    )

    if not is_discredited_evidence:
        # Base points for attaching screenshots
        if has_payment:
            score += 8.0
        if has_comm:
            score += 6.0

        # Bonuses for verified corroborating details
        if is_utr_valid:
            score += 8.0  # Fresh valid 12-digit banking UTR

        if amount_match_status == "MATCH":
            score += 4.0

        if call_log_match_status == "MATCH":
            score += 4.0
        elif call_log_match_status == "MISMATCH":
            score = max(0.0, score - 6.0)

    # Cap score between 0.0 and 30.0
    quality_score = 0.0 if is_discredited_evidence else max(0.0, min(30.0, score))

    # Overall verification status
    if is_discredited_evidence or len(inconsistencies) >= 2:
        verification_status = "SUSPICIOUS_TAMPERED"
    elif quality_score >= 18.0:
        verification_status = "CORROBORATED"
    else:
        verification_status = "UNVERIFIED"

    return EvidenceAnalysisResult(
        has_evidence=has_any,
        evidence_types_present=evidence_types_present,
        quality_score=round(quality_score, 1),
        extracted_utr=extracted_utr,
        is_utr_valid_format=is_utr_valid,
        is_utr_reused=is_utr_reused,
        reused_prior_report_id=reused_prior_report_id,
        extracted_amount=extracted_amount,
        amount_match_status=amount_match_status,
        call_log_match_status=call_log_match_status,
        extracted_phone=extracted_phone,
        has_established_contact_history=has_established_contact_history,
        saved_contact_name=saved_contact_name,
        call_log_context=call_log_context,
        inconsistencies=inconsistencies,
        verification_status=verification_status,
        is_neutral_no_evidence=False
    )
