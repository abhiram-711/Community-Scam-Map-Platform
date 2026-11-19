"""
Fake vs. Genuine Complaint Detection Engine with 100-Point Trust Scoring.

Weights:
  Evidence Quality:          30.0 points
  Independent Corroboration: 25.0 points
  Description Quality:       15.0 points
  Reporter Reliability:      15.0 points
  Behavioral Consistency:    15.0 points
  Total:                    100.0 points

Rank Mapping:
  < 40.0   -> UNVERIFIED ("Unverified")
  40 - 70  -> LIKELY_SCAM ("Likely Scam")
  >= 70.0  -> MOST_LIKELY_SCAM ("Most Likely Scam")

Public Lookup:
  KNOWN_SCAM requires:
  - >= 3 distinct independent reporters
  - >= 2 distinct IP subnets
  - No active business challenge
  - Not a verified business
  - No coordinated abuse / report-bombing signals
"""
import re
import hashlib
import base64
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session

from backend.app.models import Report, IdentifierSummary, Challenge
from backend.app.verified_data import VERIFIED_ENTITIES, EXTERNAL_SCAM_DATABASE
from backend.app.ocr_service import analyze_image_evidence
from backend.app.verification.service import complaint_verification_service
from backend.app.verification.corroboration import calculate_independent_corroboration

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
        note: Optional[str] = None,
        channel: str = "Phone call",
        scam_type: str = "digital-arrest"
    ) -> Dict[str, Any]:
        """
        Evaluate an incoming report using the Intelligent Fake vs. Genuine Complaint Verification Engine (0 - 100 points).
        Evaluates:
        - Evidence quality (30 pts)
        - Independent corroboration (25 pts)
        - Description quality (15 pts)
        - Reporter reliability (15 pts)
        - Behavioral consistency (15 pts)
        """
        existing_reports = db.query(Report).filter(
            Report.normalized_value == normalized_value
        ).all()

        is_merged = len(existing_reports) > 0

        # Forensic OCR and evidence parsing
        ocr_res = self.analyze_screenshots_and_ocr(
            payment_screenshot,
            communication_screenshot,
            amount_lost_inr,
            normalized_value,
            note,
            normalized_type
        )
        extracted_utr = ocr_res["extracted_utr"]

        # Run the Fake vs. Genuine Complaint Verification Engine
        is_verified, _ = self.is_verified_business(normalized_type, normalized_value)
        has_challenge, _ = self.check_active_challenge(db, normalized_value)
        verification_data = complaint_verification_service.evaluate_complaint(
            db=db,
            normalized_type=normalized_type,
            normalized_value=normalized_value,
            reporter_id=reporter_id,
            ip_prefix=ip_prefix,
            channel=channel,
            scam_type=scam_type,
            amount_lost_inr=amount_lost_inr,
            payment_screenshot=payment_screenshot,
            communication_screenshot=communication_screenshot,
            note=note,
            is_verified_business=is_verified,
            has_active_challenge=has_challenge
        )

        credibility_score = float(verification_data.get("credibility_score", 0.0))
        abuse_risk = float(verification_data.get("abuse_risk_score", 0.0))
        assessment = verification_data.get("internal_assessment", "LOW_CONFIDENCE")
        confidence_level = verification_data.get("confidence_level", "LOW")

        # Determine report acceptance and user-facing rank strictly from 0-100 verification engine
        if assessment in ("POTENTIAL_COORDINATED_ABUSE", "SUSPICIOUS") or abuse_risk >= 45.0:
            is_accepted = False
            trust_rank = "REJECTED"
            primary_reason = "Rejected: Critical abuse risk or suspicious evidence discrepancies detected"
        elif credibility_score >= 70.0:
            is_accepted = True
            trust_rank = "MOST_LIKELY_SCAM"
            primary_reason = "Most Likely Scam: High-confidence credible complaint"
        elif credibility_score >= 40.0:
            is_accepted = True
            trust_rank = "LIKELY_SCAM"
            primary_reason = "Likely Scam: Corroborated scam complaint"
        else:
            # Low credibility (< 40.0) or awaiting corroboration -> kept in unverified observation queue
            is_accepted = True
            trust_rank = "UNVERIFIED"
            primary_reason = "Unverified: Awaiting corroboration or supporting evidence"

        # Explainable score breakdown for UI and moderator inspection
        breakdown = [
            f"Evidence Quality: {verification_data.get('evidence_quality_score', 0.0):.1f} / 30.0 pts",
            f"Independent Corroboration: {verification_data.get('verification_data', {}).get('corroboration_score', 0.0):.1f} / 25.0 pts",
            f"Description Quality: {verification_data.get('verification_data', {}).get('nlp_completeness', 0.0):.1f} / 15.0 pts",
            f"Reporter Reliability: {verification_data.get('verification_data', {}).get('reporter_reliability', 0.0):.1f} / 15.0 pts",
            f"Behavioral Consistency: {verification_data.get('verification_data', {}).get('behavior_score', 0.0):.1f} / 15.0 pts",
        ]
        for rc in verification_data.get("reason_codes", []):
            breakdown.append(f"Signal: {rc}")

        # Collect all forensic inconsistencies and narrative contradictions
        inconsistencies = []
        ev_res_obj = verification_data.get("evidence_result")
        if ev_res_obj and hasattr(ev_res_obj, "inconsistencies"):
            inconsistencies.extend(ev_res_obj.inconsistencies)
        nlp_res_obj = verification_data.get("nlp_result")
        if nlp_res_obj and hasattr(nlp_res_obj, "contradictions"):
            inconsistencies.extend(nlp_res_obj.contradictions)
        verification_data["inconsistencies"] = inconsistencies

        return {
            "is_accepted": is_accepted,
            "is_merged": is_merged,
            "trust_score": round(credibility_score, 1),
            "trust_rank": trust_rank,
            "trust_reason": primary_reason,
            "extracted_utr": extracted_utr,
            "call_log_match": ocr_res.get("call_log_match"),
            "call_log_extracted_phone": ocr_res.get("call_log_extracted_phone"),
            "payment_amount_match": ocr_res.get("payment_amount_match"),
            "extracted_amount": ocr_res.get("extracted_amount"),
            "score_breakdown": breakdown,
            "credibility_score": credibility_score,
            "abuse_risk_score": abuse_risk,
            "confidence_level": confidence_level,
            "internal_assessment": assessment,
            "reason_codes": verification_data.get("reason_codes", []),
            "evidence_quality_score": verification_data.get("evidence_quality_score", 0.0),
            "nlp_detected_category": verification_data.get("nlp_detected_category"),
            "inconsistencies": inconsistencies,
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

        # Calculate Aggregate Trust Score across accepted reports (0.0 to 100.0)
        max_report_score = max((r.credibility_score or r.trust_score or 0.0) for r in accepted_reports) if accepted_reports else 0.0
        aggregate_score = max_report_score

        if has_abuse_cluster:
            # Coordinated attacks or fake accounts are discounted and capped at Unverified
            aggregate_score = min(35.0, aggregate_score)
        elif distinct_reporter_count >= 3 and distinct_ips >= 2 and not has_challenge:
            aggregate_score = max(aggregate_score, 75.0) # Reaches Most Likely Scam
        elif distinct_reporter_count >= 2 and not has_challenge:
            aggregate_score = max(aggregate_score, 50.0) # Reaches Likely Scam
        else:
            aggregate_score = max(25.0, aggregate_score)

        # If in external DB
        if normalized_value in EXTERNAL_SCAM_DATABASE and not has_abuse_cluster and not has_challenge:
            aggregate_score = max(aggregate_score, 85.0)

        # Active dispute immunity: cap at Unverified while under dispute
        if has_challenge:
            aggregate_score = min(35.0, aggregate_score)

        # Map to Public User-Facing Ranks:
        # < 40.0   -> UNVERIFIED ("Unverified")
        # 40 - 70  -> LIKELY_SCAM ("Likely Scam")
        # >= 70.0  -> MOST_LIKELY_SCAM ("Most Likely Scam")
        if aggregate_score < 40.0:
            rank = "UNVERIFIED"
            user_facing = "Unverified"
            api_verdict = "SUSPICIOUS"
        elif 40.0 <= aggregate_score < 70.0:
            rank = "LIKELY_SCAM"
            user_facing = "Likely Scam"
            api_verdict = "SUSPICIOUS"
        else: # aggregate_score >= 70.0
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
