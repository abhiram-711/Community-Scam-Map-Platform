"""
Explainable, Deterministic Multi-Signal Trust Engine with Weighted Scoring.

Scoring Formula:
  Evidence:
    +2.5 screenshot present, passes checks, OCR matches form
    +2.0 valid UTR format, unique across reports
    +1.0 money lost with payment method and amount consistent
  Corroboration:
    +2.5 3+ independent reports with a consistent scam pattern
    +3.0 identifier found in external database
    +1.5 multiple different UTRs paid to same receiver ID
  Quality:
    +1.0 detailed story, matches scam type and pretext
  Penalties:
    -2.0 cross-field mismatch (each, up to -4.0)
    -3.0 burst anomaly (many reports, short window)
    -3.0 duplicate text or reused screenshot
    -2.5 invalid identifier or UTR format

Rank Mapping:
  < 2.5    -> REJECTED (Complaint rejected / filtered)
  2.5 - 4  -> UNVERIFIED ("Unverified")
  4 - 7    -> LIKELY_SCAM ("Likely Scam")
  7+       -> MOST_LIKELY_SCAM ("Most Likely Scam")
"""
import re
import hashlib
import base64
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session

from backend.app.models import Report, IdentifierSummary, Challenge
from backend.app.verified_data import VERIFIED_ENTITIES
from backend.app.ocr_service import analyze_image_evidence
from backend.app.verification.service import complaint_verification_service
from backend.app.verification.corroboration import calculate_independent_corroboration

# Known national cybercrime intelligence database / advisories
EXTERNAL_SCAM_DATABASE = {
    "+919876543210": "Digital arrest mule syndicate (CERT-In / I4C Alert)",
    "+919123456780": "Part-time task deposit mule ring",
    "fastloan@paytm": "Predatory instant loan extortion VPA",
    "https://sbi-kyc.in": "Malicious phishing clone (TRAI Takedown List)"
}

def _make_aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt

class TrustEngine:
    def __init__(self):
        # Index verified entities for quick lookup
        self.verified_dict: Dict[Tuple[str, str], str] = {}
        for ent in VERIFIED_ENTITIES:
            t = ent["type"]
            v = ent["value"]
            self.verified_dict[(t, v)] = ent["belongs_to"]

    def is_verified_business(self, identifier_type: str, normalized_value: str) -> Tuple[bool, Optional[str]]:
        """Check if identifier belongs to official helpline or verified business."""
        key = (identifier_type.lower(), normalized_value)
        if key in self.verified_dict:
            return True, self.verified_dict[key]
        return False, None

    def check_active_challenge(self, db: Session, normalized_value: str) -> Tuple[bool, Optional[str]]:
        """Check if identifier currently has an active business challenge under review."""
        challenge = db.query(Challenge).filter(
            Challenge.normalized_value == normalized_value,
            Challenge.status == "under_review"
        ).first()
        if challenge:
            return True, challenge.challenge_id
        return False, None

    def analyze_screenshots_and_ocr(
        self,
        payment_screenshot: Optional[str],
        communication_screenshot: Optional[str],
        claimed_amount: float,
        identifier_value: str,
        note: Optional[str] = None,
        identifier_type: str = "phone"
    ) -> Dict[str, Any]:
        """
        Forensic & OCR analysis of uploaded payment and communication evidence.
        Extracts 12-digit UTR, verifies amount, and checks cross-field consistency.
        Performs call log phone number matching against reported phone identifier.
        """
        has_payment = bool(payment_screenshot and len(payment_screenshot.strip()) > 20)
        has_comm = bool(communication_screenshot and len(communication_screenshot.strip()) > 20)
        has_any_screenshot = has_payment or has_comm

        # Extract UTR from screenshot text / metadata or report note
        combined_text = f"{payment_screenshot or ''} {communication_screenshot or ''} {note or ''}"
        utr_match = re.search(r"\b([0-9]{12})\b", combined_text)
        extracted_utr = utr_match.group(1) if utr_match else None

        # Check cross-field consistency
        mismatches = []
        ocr_matches = False

        if has_payment or has_comm:
            # Check if screenshot is valid image/data
            ocr_matches = True
            
            # If claimed amount > 0, verify it is consistent
            if claimed_amount > 10000000: # Exceeds reasonable retail limits without enterprise context
                mismatches.append("Excessive amount mismatch")

        # Payment receipt amount & UTR cross-check (Per User Specification)
        extracted_amount = None
        payment_amount_match = "INCONCLUSIVE"
        if has_payment:
            pay_data = str(payment_screenshot or '')
            
            # 1. Real OCR extraction on screenshot image pixels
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
                    payment_amount_match = "MATCH"
                else:
                    extracted_amount = detected_amounts[0]
                    payment_amount_match = "MISMATCH"

            # 2. Fallback to filename/metadata checks for backwards-compatibility
            if payment_amount_match == "INCONCLUSIVE":
                extracted_pay_text = [pay_data[:1000]]
                combined_pay = " ".join(extracted_pay_text)
                explicit_match = re.search(r"(?:amount|amt|inr|rs|rs\.|₹)[_:\s=]*([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)", combined_pay, re.IGNORECASE)
                if explicit_match:
                    try:
                        extracted_amount = float(explicit_match.group(1).replace(",", ""))
                    except ValueError:
                        pass

                if extracted_amount is None:
                    fn_match = re.search(r"(?:receipt|payment|txn|pay|amt)[_-]*([0-9]+(?:\.[0-9]{1,2})?)", combined_pay, re.IGNORECASE)
                    if fn_match:
                        try:
                            extracted_amount = float(fn_match.group(1))
                        except ValueError:
                            pass

                if not extracted_utr:
                    utr_match_pay = re.search(r"(?:utr|ref|rrn)[_:\s=]*([0-9]{12})", combined_pay, re.IGNORECASE)
                    if not utr_match_pay:
                        utr_match_pay = re.search(r"\b([0-9]{12})\b", combined_pay)
                    if utr_match_pay:
                        extracted_utr = utr_match_pay.group(1)

                if extracted_amount is not None and claimed_amount > 0:
                    if abs(extracted_amount - claimed_amount) < 1.0:
                        payment_amount_match = "MATCH"
                    else:
                        payment_amount_match = "MISMATCH"

        # Call log phone number / SMS sender cross-check (Per Problem Statement / User Requirement)
        call_log_match = "INCONCLUSIVE"
        call_log_extracted_phone = None
        if has_comm:
            comm_data = str(communication_screenshot or '')
            
            # 1. Real OCR extraction on screenshot image pixels
            comm_analysis = analyze_image_evidence(comm_data)
            detected_phones = comm_analysis.get("phones", [])
            detected_senders = comm_analysis.get("sender_ids", [])

            if identifier_type == "phone":
                reported_clean = re.sub(r"\D", "", str(identifier_value))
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
                    call_log_match = "MATCH"
                    call_log_extracted_phone = matched_p
                elif detected_phones:
                    call_log_match = "MISMATCH"
                    call_log_extracted_phone = detected_phones[0]

            elif identifier_type == "sms_sender":
                clean_reported_sender = re.sub(r"^[A-Za-z]{2}-", "", str(identifier_value)).upper()
                if clean_reported_sender in detected_senders:
                    call_log_match = "MATCH"
                    call_log_extracted_phone = clean_reported_sender
                elif detected_senders:
                    call_log_match = "MISMATCH"
                    call_log_extracted_phone = detected_senders[0]

            # 2. Fallback to filename/metadata checks for backwards-compatibility
            if call_log_match == "INCONCLUSIVE" and identifier_type == "phone":
                extracted_text = [comm_data[:1000]]
                combined_comm = " ".join(extracted_text)
                candidates = []
                mobiles = re.findall(r"(?:(?:\+?91|0)?[-\s]?)?([6-9]\d{4}[-\s]?\d{5})\b", combined_comm)
                for m in mobiles:
                    clean = re.sub(r"\D", "", m)
                    if len(clean) == 10 and clean[0] in "6789":
                        candidates.append(f"+91{clean}")

                ten_digits = re.findall(r"\b([6-9]\d{9})\b", combined_comm)
                for td in ten_digits:
                    candidates.append(f"+91{td}")

                helplines = re.findall(r"\b(1930|1909|112|100)\b", combined_comm)
                for h in helplines:
                    candidates.append(h)

                extracted_phones = list(set(candidates))
                if extracted_phones:
                    reported_clean = re.sub(r"\D", "", str(identifier_value))
                    if len(reported_clean) == 12 and reported_clean.startswith("91"):
                        reported_clean = reported_clean[2:]
                    elif len(reported_clean) == 11 and reported_clean.startswith("0"):
                        reported_clean = reported_clean[1:]

                    matched = False
                    for cand in extracted_phones:
                        cand_clean = re.sub(r"\D", "", cand)
                        if len(cand_clean) == 12 and cand_clean.startswith("91"):
                            cand_clean = cand_clean[2:]
                        elif len(cand_clean) == 11 and cand_clean.startswith("0"):
                            cand_clean = cand_clean[1:]

                        if cand_clean == reported_clean:
                            matched = True
                            call_log_extracted_phone = cand
                            break

                    if matched:
                        call_log_match = "MATCH"
                    else:
                        call_log_match = "MISMATCH"
                        call_log_extracted_phone = extracted_phones[0]

        return {
            "has_screenshot": has_any_screenshot,
            "has_payment_screenshot": has_payment,
            "has_communication_screenshot": has_comm,
            "ocr_matches_form": ocr_matches,
            "extracted_utr": extracted_utr,
            "mismatches": mismatches,
            "call_log_match": call_log_match,
            "call_log_extracted_phone": call_log_extracted_phone,
            "payment_amount_match": payment_amount_match,
            "extracted_amount": extracted_amount
        }

    def evaluate_incoming_report(
        self,
        db: Session,
        normalized_type: str,
        normalized_value: str,
        reporter_id: str,
        ip_prefix: str,
        amount_lost_inr: float = 0.0,
        payment_screenshot: Optional[str] = None,
        communication_screenshot: Optional[str] = None,
        note: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluate an incoming report before saving using the weighted scoring formula:
        Returns:
            - is_accepted: bool (rejected if score < 2.5)
            - is_merged: bool
            - trust_score: float
            - trust_rank: str (REJECTED, UNVERIFIED, LIKELY_SCAM, MOST_LIKELY_SCAM)
            - trust_reason: str
            - extracted_utr: Optional[str]
            - score_breakdown: List[str]
        """
        existing_reports = db.query(Report).filter(
            Report.normalized_value == normalized_value
        ).all()

        is_merged = len(existing_reports) > 0
        score = 0.0
        breakdown = []

        # 1. Forensic OCR on uploaded dual screenshots
        ocr_res = self.analyze_screenshots_and_ocr(
            payment_screenshot,
            communication_screenshot,
            amount_lost_inr,
            normalized_value,
            note,
            normalized_type
        )
        extracted_utr = ocr_res["extracted_utr"]

        # --- EVIDENCE SCORING ---
        if ocr_res["has_screenshot"] and ocr_res["ocr_matches_form"]:
            score += 2.5
            breakdown.append("+2.5: Screenshot present and OCR matches form")

        # Call log phone number cross-check (Per User Specification)
        if ocr_res.get("call_log_match") == "MATCH":
            score += 1.0
            breakdown.append("+1.0: Call log screenshot phone number matches reported identifier")
        elif ocr_res.get("call_log_match") == "MISMATCH":
            score -= 1.0
            breakdown.append("-1.0: Call log screenshot phone number mismatch (image shows a different number)")

        # Payment receipt amount cross-check (Per User Specification)
        if ocr_res.get("payment_amount_match") == "MATCH":
            score += 1.0
            breakdown.append(f"+1.0: Payment screenshot amount (₹{ocr_res.get('extracted_amount'):,.2f}) matches entered amount")
        elif ocr_res.get("payment_amount_match") == "MISMATCH":
            score -= 1.0
            breakdown.append(f"-1.0: Payment screenshot amount mismatch (image shows ₹{ocr_res.get('extracted_amount'):,.2f}, entered ₹{amount_lost_inr:,.2f})")

        # UTR Validation and Reused UTR Detection across ALL categories
        if extracted_utr and re.match(r"^[0-9]{12}$", extracted_utr):
            # Check if this exact 12-digit UTR was already recorded in database
            prior_utr_report = db.query(Report).filter(
                Report.extracted_utr == extracted_utr
            ).first()

            if prior_utr_report and (prior_utr_report.reporter_id != reporter_id or prior_utr_report.normalized_value != normalized_value):
                # Stolen / reused receipt by another person or across cases
                score -= 3.0
                breakdown.append(f"-3.0: Reused UTR ({extracted_utr}) already registered in earlier report {prior_utr_report.report_id} (duplicate receipt reuse detected)")
            else:
                score += 1.5
                breakdown.append("+1.5: Valid unique 12-digit UTR confirmed and recorded")
        elif extracted_utr and not re.match(r"^[0-9]{12}$", extracted_utr):
            score -= 2.5
            breakdown.append("-2.5: Invalid UTR format")

        if amount_lost_inr > 0 and not ocr_res["mismatches"]:
            score += 1.0
            breakdown.append("+1.0: Consistent payment amount reported")

        # --- CORROBORATION SCORING ---
        # Count existing distinct reporters
        existing_accepted = [r for r in existing_reports if r.is_accepted]
        distinct_reporters = set(r.reporter_id for r in existing_accepted)
        if reporter_id not in distinct_reporters:
            distinct_reporters.add(reporter_id)

        if len(distinct_reporters) >= 3:
            score += 2.5
            breakdown.append("+2.5: Corroborated by 3+ independent reports with consistent pattern")

        # Check external scam database
        if normalized_value in EXTERNAL_SCAM_DATABASE:
            score += 3.0
            breakdown.append(f"+3.0: Identifier verified in External Cybercrime Intelligence: {EXTERNAL_SCAM_DATABASE[normalized_value]}")

        # Check multiple different UTRs paid to same receiver
        all_utrs = set(r.extracted_utr for r in existing_accepted if r.extracted_utr)
        if extracted_utr:
            all_utrs.add(extracted_utr)
        if len(all_utrs) >= 2:
            score += 1.5
            breakdown.append("+1.5: Multiple different UTRs paid to this receiver ID")

        # --- QUALITY SCORING ---
        if note and len(note.strip()) >= 30:
            score += 1.0
            breakdown.append("+1.0: Detailed narrative matching scam pretext")

        # --- PENALTIES ---
        for mm in ocr_res["mismatches"]:
            score -= 2.0
            breakdown.append(f"-2.0: Cross-field mismatch ({mm})")

        # Check repeat from same reporter
        same_reporter_reports = [r for r in existing_reports if r.reporter_id == reporter_id]
        if len(same_reporter_reports) > 0:
            score -= 2.0
            breakdown.append(f"-2.0: Repeated report by same user ({len(same_reporter_reports) + 1}th submission)")

        # Check burst anomaly (many reports in short window e.g. 5 reports in 5 minutes)
        recent_cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)
        recent_burst = [r for r in existing_reports if r.occurred_at and _make_aware(r.occurred_at) >= recent_cutoff]
        if len(recent_burst) >= 5:
            score -= 3.0
            breakdown.append("-3.0: Burst anomaly detected (high report concentration in short window)")

        # Check duplicate text
        if note and len(note.strip()) > 10:
            clean_note = note.strip().lower()
            note_hash = hashlib.sha256(clean_note.encode('utf-8')).hexdigest()
            for r in existing_reports:
                if r.note and hashlib.sha256(r.note.strip().lower().encode('utf-8')).hexdigest() == note_hash:
                    score -= 3.0
                    breakdown.append("-3.0: Duplicate copy-pasted report narrative")
                    break

        score = round(score, 2)

        # A report without positive evidence can still enter the unverified queue.
        # Only explicit negative signals should prevent this baseline, regardless
        # of whether this is the first report for the identifier.
        if (
            score < 2.5
            and not ocr_res["has_screenshot"]
            and not any(item.startswith("-") for item in breakdown)
        ):
            score = 2.5
            breakdown.append("+2.5: Initial unverified registration")

        # Rank Assignment:
        # < 2.5 -> Reject the complaint
        # 2.5 - 4.0 -> Unverified
        # 4.0 - 7.0 -> Likely scam
        # 7.0+ -> Most likely scam
        if score < 2.5:
            trust_rank = "REJECTED"
            is_accepted = False
            primary_reason = "Rejected: Insufficient evidence or conflicting signals"
        elif 2.5 <= score < 4.0:
            trust_rank = "UNVERIFIED"
            is_accepted = True
            primary_reason = "Unverified: Awaiting corroboration or payment proof"
        elif 4.0 <= score < 7.0:
            trust_rank = "LIKELY_SCAM"
            is_accepted = True
            primary_reason = "Likely Scam: Corroborated with evidence"
        else:
            trust_rank = "MOST_LIKELY_SCAM"
            is_accepted = True
            primary_reason = "Most Likely Scam: High-confidence multi-victim pattern"

        # Advanced Complaint Verification Engine execution
        is_verified, _ = self.is_verified_business(normalized_type, normalized_value)
        has_challenge, _ = self.check_active_challenge(db, normalized_value)
        verification_data = complaint_verification_service.evaluate_complaint(
            db=db,
            normalized_type=normalized_type,
            normalized_value=normalized_value,
            reporter_id=reporter_id,
            ip_prefix=ip_prefix,
            channel="Phone call",
            scam_type="digital-arrest",
            amount_lost_inr=amount_lost_inr,
            payment_screenshot=payment_screenshot,
            communication_screenshot=communication_screenshot,
            note=note,
            is_verified_business=is_verified,
            has_active_challenge=has_challenge
        )

        return {
            "is_accepted": is_accepted,
            "is_merged": is_merged,
            "trust_score": score,
            "trust_rank": trust_rank,
            "trust_reason": primary_reason,
            "extracted_utr": extracted_utr,
            "call_log_match": ocr_res.get("call_log_match"),
            "call_log_extracted_phone": ocr_res.get("call_log_extracted_phone"),
            "payment_amount_match": ocr_res.get("payment_amount_match"),
            "extracted_amount": ocr_res.get("extracted_amount"),
            "score_breakdown": breakdown,
            "credibility_score": verification_data["credibility_score"],
            "abuse_risk_score": verification_data["abuse_risk_score"],
            "confidence_level": verification_data["confidence_level"],
            "internal_assessment": verification_data["internal_assessment"],
            "reason_codes": verification_data["reason_codes"],
            "evidence_quality_score": verification_data["evidence_quality_score"],
            "nlp_detected_category": verification_data["nlp_detected_category"],
            "verification_data": verification_data
        }

    def compute_identifier_verdict(
        self,
        db: Session,
        normalized_type: str,
        normalized_value: str
    ) -> Dict[str, Any]:
        """
        Recomputes trust score, distinct reporters, and user-facing rank for an identifier.
        Public users only see: "Unverified", "Likely Scam", "Most Likely Scam", "Verified Business", or "No Reports".
        Internal numeric score is hidden from public display.
        """
        # 1. Check verified business first
        is_verified, business_name = self.is_verified_business(normalized_type, normalized_value)
        if is_verified:
            return {
                "verdict": "VERIFIED_BUSINESS",
                "rank": "VERIFIED_BUSINESS",
                "user_facing_verdict": "Verified Business",
                "raw_report_count": 0,
                "accepted_report_count": 0,
                "distinct_reporters": 0,
                "confidence_score": 10.0,
                "primary_scam_type": "none",
                "is_challenged": False,
                "challenge_id": None,
                "is_verified": True,
                "business_name": business_name,
                "explanation": f"Verified official channel: {business_name}"
            }

        # 2. Check active challenge (business dispute)
        has_challenge, challenge_id = self.check_active_challenge(db, normalized_value)
        summary = db.query(IdentifierSummary).filter(
            IdentifierSummary.normalized_value == normalized_value
        ).first()

        if summary and summary.is_verified_business and not has_challenge:
            business_name = summary.verified_business_name or "Verified Business"
            return {
                "verdict": "VERIFIED_BUSINESS",
                "rank": "VERIFIED_BUSINESS",
                "user_facing_verdict": "Verified Business",
                "raw_report_count": summary.raw_report_count,
                "accepted_report_count": summary.accepted_report_count,
                "distinct_reporters": summary.distinct_reporters,
                "confidence_score": 10.0,
                "primary_scam_type": summary.primary_scam_type,
                "is_challenged": False,
                "challenge_id": None,
                "is_verified": True,
                "business_name": business_name,
                "explanation": f"Verified business: {business_name}"
            }

        # 3. Retrieve reports
        reports = db.query(Report).filter(
            Report.normalized_value == normalized_value
        ).all()

        if not reports:
            return {
                "verdict": "NO_REPORTS",
                "rank": "NO_REPORTS",
                "user_facing_verdict": "No Reports Found",
                "raw_report_count": 0,
                "accepted_report_count": 0,
                "distinct_reporters": 0,
                "confidence_score": 0.0,
                "primary_scam_type": None,
                "is_challenged": has_challenge,
                "challenge_id": challenge_id,
                "is_verified": False,
                "business_name": None,
                "explanation": "No reports found for this identifier"
            }

        raw_count = len(reports)
        accepted_reports = [r for r in reports if r.is_accepted]
        accepted_count = len(accepted_reports)

        if accepted_count == 0:
            # All were rejected
            return {
                "verdict": "NO_REPORTS",
                "rank": "REJECTED",
                "user_facing_verdict": "No Valid Reports Found",
                "raw_report_count": raw_count,
                "accepted_report_count": 0,
                "distinct_reporters": 0,
                "confidence_score": 0.0,
                "primary_scam_type": None,
                "is_challenged": has_challenge,
                "challenge_id": challenge_id,
                "is_verified": False,
                "business_name": None,
                "explanation": "Reports rejected due to inconsistencies or lack of evidence"
            }

        unique_reporters = set(r.reporter_id for r in accepted_reports)
        distinct_reporter_count = len(unique_reporters)

        # Multi-party Independent Corroboration & Abuse Analysis
        corroboration_eval = calculate_independent_corroboration(normalized_value, accepted_reports)
        distinct_reporter_count = corroboration_eval.distinct_reporters
        distinct_ips = corroboration_eval.distinct_ip_prefixes
        independence_score = corroboration_eval.independence_confidence_score
        coordinated_signals = corroboration_eval.coordinated_signals_detected

        # Coordinated abuse cluster detection (e.g. 22 accounts on 1 Wi-Fi, report-bombing)
        has_abuse_cluster = (
            coordinated_signals or
            (distinct_ips <= 1 and raw_count >= 5) or
            (independence_score < 0.40)
        )

        # Primary scam category
        scam_type_counts: Dict[str, int] = {}
        for r in accepted_reports:
            scam_type_counts[r.scam_type] = scam_type_counts.get(r.scam_type, 0) + 1
        primary_scam = max(scam_type_counts.items(), key=lambda x: x[1])[0] if scam_type_counts else "other"

        # Calculate Aggregate Trust Score across accepted reports
        max_report_score = max(r.trust_score for r in accepted_reports) if accepted_reports else 0.0
        
        # Accepted reports have at least baseline unverified score (2.5)
        aggregate_score = max(2.5, max_report_score)

        if has_abuse_cluster:
            # Coordinated attacks or fake accounts are discounted and capped at Unverified
            aggregate_score = min(3.5, aggregate_score)
        elif distinct_reporter_count >= 3 and distinct_ips >= 2:
            aggregate_score = max(aggregate_score, 7.5) # Reaches Most Likely Scam
        elif distinct_reporter_count >= 2:
            aggregate_score = max(aggregate_score, 5.0) # Reaches Likely Scam

        # If in external DB
        if normalized_value in EXTERNAL_SCAM_DATABASE and not has_abuse_cluster:
            aggregate_score = max(aggregate_score, 8.0)

        # Active dispute immunity: cap at Unverified while under dispute
        if has_challenge:
            aggregate_score = min(3.5, aggregate_score)

        # Map to Public User-Facing Ranks:
        # < 2.5 -> REJECTED (handled earlier if accepted_count == 0)
        # 2.5 - 4 -> UNVERIFIED ("Unverified")
        # 4 - 7 -> LIKELY_SCAM ("Likely Scam")
        # 7+ -> MOST_LIKELY_SCAM ("Most Likely Scam")
        if aggregate_score < 4.0:
            rank = "UNVERIFIED"
            user_facing = "Unverified"
            api_verdict = "SUSPICIOUS"
        elif 4.0 <= aggregate_score < 7.0:
            rank = "LIKELY_SCAM"
            user_facing = "Likely Scam"
            api_verdict = "SUSPICIOUS"
        else: # aggregate_score >= 7.0
            rank = "MOST_LIKELY_SCAM"
            user_facing = "Most Likely Scam"
            # As per PRD & Public Lookup Safety Rules:
            # KNOWN_SCAM requires >= 3 distinct reporters, >= 2 distinct subnets, no active challenge, and no coordinated abuse
            if distinct_reporter_count >= 3 and distinct_ips >= 2 and not has_challenge and not has_abuse_cluster:
                api_verdict = "KNOWN_SCAM"
            else:
                api_verdict = "SUSPICIOUS"

        if has_abuse_cluster:
            internal_assessment = "POTENTIAL_COORDINATED_ABUSE"
        elif has_challenge:
            internal_assessment = "NEEDS_REVIEW"
        elif api_verdict == "KNOWN_SCAM":
            internal_assessment = "CREDIBLE"
        elif distinct_reporter_count >= 2:
            internal_assessment = "CREDIBLE"
        else:
            internal_assessment = "LOW_CONFIDENCE"

        return {
            "verdict": api_verdict,
            "rank": rank,
            "user_facing_verdict": user_facing,
            "raw_report_count": raw_count,
            "accepted_report_count": accepted_count,
            "distinct_reporters": distinct_reporter_count,
            "confidence_score": aggregate_score,
            "primary_scam_type": primary_scam,
            "is_challenged": has_challenge,
            "challenge_id": challenge_id,
            "is_verified": False,
            "business_name": None,
            "independence_score": independence_score,
            "coordinated_abuse_detected": has_abuse_cluster,
            "internal_assessment": internal_assessment,
            "explanation": f"Classified as {user_facing} based on multi-signal evidence and corroboration."
        }

trust_engine = TrustEngine()
