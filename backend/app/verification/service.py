"""
Verification Service Orchestrator.
Coordinates Evidence Analysis, NLP Analysis, Reporter Reputation,
Independent Corroboration, and Abuse Detection into a unified evaluation pipeline.
"""
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from backend.app.models import Report, IdentifierSummary, Challenge
from backend.app.verified_data import VERIFIED_ENTITIES
from backend.app.verification.config import default_config, VerificationConfig
from backend.app.verification.evidence_analyzer import analyze_evidence, EvidenceAnalysisResult
from backend.app.verification.nlp_analyzer import analyze_complaint_description, NLPAnalysisResult
from backend.app.verification.reputation import evaluate_reporter_reputation, ReporterReputationResult
from backend.app.verification.corroboration import calculate_independent_corroboration, CorroborationResult
from backend.app.verification.abuse_detector import detect_abuse_patterns, AbuseAnalysisResult
from backend.app.verification.scoring_engine import calculate_trust_score, TrustScoreResult

class ComplaintVerificationService:
    def __init__(self, config: Optional[VerificationConfig] = None):
        self.config = config or default_config

    def evaluate_complaint(
        self,
        db: Session,
        normalized_type: str,
        normalized_value: str,
        reporter_id: str,
        ip_prefix: str,
        channel: str,
        scam_type: str,
        amount_lost_inr: float = 0.0,
        payment_screenshot: Optional[str] = None,
        communication_screenshot: Optional[str] = None,
        note: Optional[str] = None,
        occurred_at: Optional[datetime] = None,
        pincode: Optional[str] = None,
        is_verified_business: bool = False,
        has_active_challenge: bool = False
    ) -> Dict[str, Any]:
        """
        Executes complete verification pipeline:
        POST /reports -> Identifier normalization -> Duplicate detection ->
        Behavioral abuse detection -> Evidence analysis -> NLP complaint analysis ->
        Complaint credibility scoring -> Storage & Lookup updates.
        """
        # 1. Fetch prior existing reports for this identifier
        existing_reports = []
        if db:
            existing_reports = db.query(Report).filter(
                Report.normalized_value == normalized_value
            ).all()

        prior_notes = [
            r.note for r in existing_reports
            if r.note and len(r.note.strip()) >= 15
        ]

        # 2. Evidence Analysis (0.0 to 30.0)
        evidence_res = analyze_evidence(
            db=db,
            payment_screenshot=payment_screenshot,
            communication_screenshot=communication_screenshot,
            claimed_amount=amount_lost_inr,
            reported_identifier_value=normalized_value,
            reported_identifier_type=normalized_type,
            reported_scam_type=scam_type,
            note=note,
            current_reporter_id=reporter_id
        )

        # 3. NLP Analysis (0.0 to 15.0)
        nlp_res = analyze_complaint_description(
            description=note,
            reported_scam_type=scam_type,
            claimed_amount=amount_lost_inr,
            reported_channel=channel,
            prior_descriptions=prior_notes,
            config=self.config
        )

        # 4. Reporter Reputation (0.0 to 15.0)
        rep_res = evaluate_reporter_reputation(
            db=db,
            reporter_id=reporter_id,
            current_target_value=normalized_value
        )

        # 5. Independent Corroboration (0.0 to 25.0)
        # Combine existing accepted reports + incoming report
        incoming_simulated = {
            "reporter_id": reporter_id,
            "ip_prefix": ip_prefix,
            "extracted_utr": evidence_res.extracted_utr,
            "note": note,
            "normalized_value": normalized_value,
            "is_accepted": True
        }
        all_eval_reports = [r for r in existing_reports if r.is_accepted] + [incoming_simulated]
        corroboration_res = calculate_independent_corroboration(
            identifier=normalized_value,
            reports=all_eval_reports
        )

        # 6. Abuse & Campaign Detection
        abuse_res = detect_abuse_patterns(
            identifier=normalized_value,
            incoming_reporter_id=reporter_id,
            incoming_ip_prefix=ip_prefix,
            incoming_note=note,
            incoming_timestamp=occurred_at,
            existing_reports=existing_reports,
            is_verified_business=is_verified_business,
            has_active_challenge=has_active_challenge
        )

        # 7. Trust Scoring Engine (0 to 100)
        score_res = calculate_trust_score(
            report={
                "identifier_type": normalized_type,
                "identifier_value": normalized_value,
                "amount_lost_inr": amount_lost_inr,
                "note": note,
                "scam_type": scam_type
            },
            evidence=evidence_res,
            reporter_history=rep_res,
            corroboration=corroboration_res,
            behavior=abuse_res,
            nlp_analysis=nlp_res,
            config=self.config
        )

        # Map to legacy 0.0 - 10.0 trust scale for seamless backwards compatibility
        # 0 - 100 mapped to 0.0 - 10.0 scale
        legacy_score = round(score_res.credibility_score / 10.0, 2)
        
        # Determine acceptance and legacy rank:
        is_accepted = True
        if score_res.assessment == "POTENTIAL_COORDINATED_ABUSE" and (abuse_res.is_fake_accounts_cluster or abuse_res.is_self_duplication):
            # Coordinated abuse or self-duplicate spam
            is_accepted = False
            legacy_rank = "REJECTED"
            primary_reason = "Rejected: Coordinated abuse or duplicate submission detected"
        elif evidence_res.is_utr_reused:
            is_accepted = False
            legacy_rank = "REJECTED"
            primary_reason = "Rejected: Stolen or reused payment receipt detected"
        elif score_res.assessment == "SUSPICIOUS" or evidence_res.amount_match_status == "MISMATCH" or getattr(evidence_res, "has_established_contact_history", False):
            is_accepted = False
            legacy_rank = "REJECTED"
            primary_reason = "Rejected: Suspicious report flagged with evidence discrepancies or personal dispute indicators"
        elif score_res.credibility_score < 25.0 and abuse_res.abuse_risk_score >= 50.0:
            is_accepted = False
            legacy_rank = "REJECTED"
            primary_reason = "Rejected: Conflicting signals and high abuse risk"
        elif score_res.credibility_score >= 70.0 and corroboration_res.distinct_reporters >= 3 and score_res.assessment == "CREDIBLE":
            legacy_rank = "MOST_LIKELY_SCAM"
            primary_reason = "Most Likely Scam: High credibility multi-victim verification"
        elif score_res.credibility_score >= 40.0 and score_res.assessment not in ("SUSPICIOUS", "POTENTIAL_COORDINATED_ABUSE", "REJECTED"):
            legacy_rank = "LIKELY_SCAM"
            primary_reason = "Likely Scam: Corroborated with evidence"
        else:
            legacy_rank = "UNVERIFIED"
            primary_reason = "Unverified: Awaiting independent corroboration"

        # Build detailed explainable breakdown strings
        breakdown_lines = [
            f"+{score_res.breakdown['evidence_quality']} pts: Evidence Quality ({evidence_res.verification_status})",
            f"+{score_res.breakdown['independent_corroboration']} pts: Corroboration ({corroboration_res.distinct_reporters} distinct reporters, {corroboration_res.distinct_ip_prefixes} subnets)",
            f"+{score_res.breakdown['description_quality']} pts: Description Completeness ({nlp_res.word_count} words, category: {nlp_res.detected_category})",
            f"+{score_res.breakdown['reporter_reliability']} pts: Reporter Reliability ({rep_res.reputation_tier})",
            f"+{score_res.breakdown['behavioral_consistency']} pts: Behavioral Consistency"
        ]
        if abuse_res.abuse_risk_score > 0:
            breakdown_lines.append(f"⚠️ Abuse Risk Score: {abuse_res.abuse_risk_score}/100")
        for r in abuse_res.reasons:
            breakdown_lines.append(f"Signal: {r}")

        return {
            "is_accepted": is_accepted,
            "is_merged": len(existing_reports) > 0,
            "trust_score": legacy_score,
            "trust_rank": legacy_rank,
            "trust_reason": primary_reason,
            "credibility_score": score_res.credibility_score,
            "abuse_risk_score": score_res.abuse_risk_score,
            "confidence_level": score_res.confidence_level,
            "internal_assessment": score_res.assessment,
            "reason_codes": score_res.reason_codes,
            "evidence_quality_score": evidence_res.quality_score,
            "extracted_utr": evidence_res.extracted_utr,
            "call_log_match": evidence_res.call_log_match_status,
            "call_log_extracted_phone": evidence_res.extracted_phone,
            "payment_amount_match": evidence_res.amount_match_status,
            "extracted_amount": evidence_res.extracted_amount,
            "nlp_detected_category": nlp_res.detected_category,
            "score_breakdown": breakdown_lines,
            "evidence_result": evidence_res,
            "nlp_result": nlp_res,
            "reputation_result": rep_res,
            "corroboration_result": corroboration_res,
            "abuse_result": abuse_res,
            "trust_score_result": score_res
        }

complaint_verification_service = ComplaintVerificationService()
