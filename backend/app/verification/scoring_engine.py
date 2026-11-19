"""
Trust Scoring Engine for Complaint Credibility & Abuse Risk Evaluation.
Implements calculate_trust_score(...) with configurable weights (Evidence: 30,
Corroboration: 25, Description: 15, Reporter: 15, Behavior: 15) summing to 100.
Distinguishes CREDIBLE, SUSPICIOUS, LOW_CONFIDENCE, POTENTIAL_COORDINATED_ABUSE, and NEEDS_REVIEW.
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from backend.app.verification.config import default_config, VerificationConfig
from backend.app.verification.evidence_analyzer import EvidenceAnalysisResult
from backend.app.verification.reputation import ReporterReputationResult
from backend.app.verification.corroboration import CorroborationResult
from backend.app.verification.abuse_detector import AbuseAnalysisResult
from backend.app.verification.nlp_analyzer import NLPAnalysisResult

@dataclass
class TrustScoreResult:
    credibility_score: float  # 0.0 to 100.0
    abuse_risk_score: float  # 0.0 to 100.0
    confidence_level: str  # "LOW", "MEDIUM", "HIGH"
    assessment: str  # "CREDIBLE", "SUSPICIOUS", "LOW_CONFIDENCE", "POTENTIAL_COORDINATED_ABUSE", "NEEDS_REVIEW"
    reason_codes: List[str] = field(default_factory=list)
    breakdown: Dict[str, float] = field(default_factory=dict)
    summary_verdict_compatible: str = "SUSPICIOUS"

def calculate_trust_score(
    report: Any,
    evidence: Any,
    reporter_history: Any,
    corroboration: Any,
    behavior: Any,
    nlp_analysis: Optional[Any] = None,
    config: Optional[VerificationConfig] = None
) -> TrustScoreResult:
    """
    Computes an explainable credibility score (0 to 100) and abuse risk score (0 to 100)
    using the five weighted pillars:
    - Evidence quality: 30 points
    - Independent corroboration: 25 points
    - Description quality: 15 points
    - Reporter reliability: 15 points
    - Behavioral consistency: 15 points
    """
    cfg = config or default_config
    reason_codes: List[str] = []

    # 1. Evidence Quality Score (0.0 to 30.0)
    if isinstance(evidence, EvidenceAnalysisResult):
        ev_score = evidence.quality_score
        ev_is_reused = evidence.is_utr_reused
        ev_amount_status = evidence.amount_match_status
        ev_call_status = evidence.call_log_match_status
        ev_is_neutral = evidence.is_neutral_no_evidence
        ev_has = evidence.has_evidence
        ev_inconsistencies = evidence.inconsistencies
        ev_has_established_contact = getattr(evidence, "has_established_contact_history", False)
    else:
        ev_score = float(evidence.get("quality_score", 0.0) if isinstance(evidence, dict) else 0.0)
        ev_is_reused = bool(evidence.get("is_utr_reused", False) if isinstance(evidence, dict) else False)
        ev_amount_status = evidence.get("amount_match_status", "INCONCLUSIVE") if isinstance(evidence, dict) else "INCONCLUSIVE"
        ev_call_status = evidence.get("call_log_match_status", "INCONCLUSIVE") if isinstance(evidence, dict) else "INCONCLUSIVE"
        ev_is_neutral = bool(evidence.get("is_neutral_no_evidence", False) if isinstance(evidence, dict) else False)
        ev_has = bool(evidence.get("has_evidence", False) if isinstance(evidence, dict) else False)
        ev_inconsistencies = evidence.get("inconsistencies", []) if isinstance(evidence, dict) else []
        ev_has_established_contact = bool(evidence.get("has_established_contact_history", False) if isinstance(evidence, dict) else False)

    # Scale evidence score to configured evidence weight
    evidence_points = min(cfg.evidence_weight, (ev_score / 30.0) * cfg.evidence_weight)
    if ev_has:
        reason_codes.append(f"EV_SCORE_{round(evidence_points, 1)}")
        if ev_amount_status == "MATCH":
            reason_codes.append("EV_AMOUNT_MATCH_CONFIRMED")
        if ev_call_status == "MATCH":
            reason_codes.append("EV_CALL_LOG_MATCH_CONFIRMED")
        if ev_amount_status == "MISMATCH":
            reason_codes.append("EV_AMOUNT_MISMATCH_EXAGGERATED_OR_FABRICATED")
        if ev_has_established_contact:
            reason_codes.append("EV_ESTABLISHED_PERSONAL_CONTACT_DISPUTE")
    else:
        reason_codes.append("EV_NO_ATTACHED_EVIDENCE_NEUTRAL")

    # 2. Corroboration Score (0.0 to 25.0)
    if isinstance(corroboration, CorroborationResult):
        corr_score = corroboration.corroboration_score
        corr_distinct_reps = corroboration.distinct_reporters
        corr_distinct_ips = corroboration.distinct_ip_prefixes
        corr_independence = corroboration.independence_confidence_score
        corr_signals = corroboration.coordinated_signals_detected
        corr_reasons = corroboration.reason_codes
    else:
        corr_score = float(corroboration.get("corroboration_score", 0.0) if isinstance(corroboration, dict) else 0.0)
        corr_distinct_reps = int(corroboration.get("distinct_reporters", 1) if isinstance(corroboration, dict) else 1)
        corr_distinct_ips = int(corroboration.get("distinct_ip_prefixes", 1) if isinstance(corroboration, dict) else 1)
        corr_independence = float(corroboration.get("independence_confidence_score", 1.0) if isinstance(corroboration, dict) else 1.0)
        corr_signals = bool(corroboration.get("coordinated_signals_detected", False) if isinstance(corroboration, dict) else False)
        corr_reasons = corroboration.get("reason_codes", []) if isinstance(corroboration, dict) else []

    corroboration_points = min(cfg.corroboration_weight, (corr_score / 25.0) * cfg.corroboration_weight)
    reason_codes.extend(corr_reasons)

    # 3. Description Quality Score (0.0 to 15.0)
    if isinstance(nlp_analysis, NLPAnalysisResult):
        desc_score = nlp_analysis.completeness_score
        nlp_contradictions = nlp_analysis.contradictions
        nlp_is_copy = nlp_analysis.is_template_or_copy
        nlp_cat = nlp_analysis.detected_category
    elif isinstance(nlp_analysis, dict):
        desc_score = float(nlp_analysis.get("completeness_score", 5.0))
        nlp_contradictions = nlp_analysis.get("contradictions", [])
        nlp_is_copy = bool(nlp_analysis.get("is_template_or_copy", False))
        nlp_cat = nlp_analysis.get("detected_category", "other")
    else:
        # Fallback based on report note
        note = getattr(report, "note", None) or (report.get("note") if isinstance(report, dict) else None) or ""
        desc_score = 10.0 if len(note.strip()) >= 30 else 5.0
        nlp_contradictions = []
        nlp_is_copy = False
        nlp_cat = getattr(report, "scam_type", "other") or "other"

    description_points = min(cfg.description_weight, (desc_score / 15.0) * cfg.description_weight)
    reason_codes.append(f"DESC_QUALITY_{round(description_points, 1)}")
    if nlp_is_copy:
        reason_codes.append("DESC_COPY_PASTED_TEMPLATE_DETECTED")
    for contra in nlp_contradictions:
        reason_codes.append(f"DESC_CONTRADICTION: {contra}")

    # 4. Reporter Reliability Score (0.0 to 15.0)
    if isinstance(reporter_history, ReporterReputationResult):
        rep_score = reporter_history.reliability_score
        rep_is_new = reporter_history.is_new_reporter
        rep_tier = reporter_history.reputation_tier
    else:
        rep_score = float(reporter_history.get("reliability_score", 7.5) if isinstance(reporter_history, dict) else 7.5)
        rep_is_new = bool(reporter_history.get("is_new_reporter", True) if isinstance(reporter_history, dict) else True)
        rep_tier = reporter_history.get("reputation_tier", "NEUTRAL") if isinstance(reporter_history, dict) else "NEUTRAL"

    reporter_points = min(cfg.reporter_weight, (rep_score / 15.0) * cfg.reporter_weight)
    if rep_is_new:
        reason_codes.append("REP_NEW_USER_NEUTRAL_BASELINE")
    else:
        reason_codes.append(f"REP_TIER_{rep_tier}")

    # 5. Behavioral Consistency Score (0.0 to 15.0)
    if isinstance(behavior, AbuseAnalysisResult):
        abuse_risk = behavior.abuse_risk_score
        b_burst = behavior.is_burst_anomaly
        b_bombing = behavior.is_report_bombing
        b_fake_acc = behavior.is_fake_accounts_cluster
        b_self_dup = behavior.is_self_duplication
        b_spike = behavior.is_genuine_spike
        b_reasons = behavior.reasons
    else:
        abuse_risk = float(behavior.get("abuse_risk_score", 0.0) if isinstance(behavior, dict) else 0.0)
        b_burst = bool(behavior.get("is_burst_anomaly", False) if isinstance(behavior, dict) else False)
        b_bombing = bool(behavior.get("is_report_bombing", False) if isinstance(behavior, dict) else False)
        b_fake_acc = bool(behavior.get("is_fake_accounts_cluster", False) if isinstance(behavior, dict) else False)
        b_self_dup = bool(behavior.get("is_self_duplication", False) if isinstance(behavior, dict) else False)
        b_spike = bool(behavior.get("is_genuine_spike", False) if isinstance(behavior, dict) else False)
        b_reasons = behavior.get("reasons", []) if isinstance(behavior, dict) else []

    # If genuine multi-victim spike, behavioral score is protected!
    if b_spike:
        behavior_points = cfg.behavior_weight
        reason_codes.append("BEHAV_GENUINE_CAMPAIGN_SPIKE_HONORED")
    else:
        penalty_ratio = min(1.0, abuse_risk / 100.0)
        behavior_points = max(0.0, cfg.behavior_weight * (1.0 - penalty_ratio))
        reason_codes.extend(b_reasons)

    # Sum total Credibility Score (0.0 to 100.0)
    raw_credibility = evidence_points + corroboration_points + description_points + reporter_points + behavior_points
    
    # Inconsistencies, amount mismatches, personal contact histories or reused receipts deduct from credibility
    if ev_is_reused:
        raw_credibility = max(0.0, raw_credibility - 40.0)
        abuse_risk = min(100.0, abuse_risk + 50.0)
        reason_codes.append("ABUSE_STOLEN_OR_REUSED_UTR_DEDUCTION")

    if ev_amount_status == "MISMATCH":
        raw_credibility = max(0.0, raw_credibility - 35.0)
        abuse_risk = min(100.0, abuse_risk + 40.0)
        reason_codes.append("ABUSE_AMOUNT_MISMATCH_DEDUCTION")

    if ev_has_established_contact:
        raw_credibility = max(0.0, raw_credibility - 35.0)
        abuse_risk = min(100.0, abuse_risk + 40.0)
        reason_codes.append("ABUSE_PERSONAL_RELATIONSHIP_HISTORY_DEDUCTION")

    # --- Assessment Categorization (Section 8) ---
    # POTENTIAL_COORDINATED_ABUSE, SUSPICIOUS, LOW_CONFIDENCE, CREDIBLE, NEEDS_REVIEW
    if b_bombing or b_fake_acc or abuse_risk >= cfg.abuse_risk_critical or corr_signals:
        assessment = "POTENTIAL_COORDINATED_ABUSE"
    elif ev_is_reused or abuse_risk >= cfg.abuse_risk_moderate or ev_amount_status == "MISMATCH" or ev_has_established_contact or ev_call_status == "MISMATCH":
        assessment = "SUSPICIOUS"
    elif nlp_contradictions or len(ev_inconsistencies) > 0:
        assessment = "NEEDS_REVIEW"
    elif raw_credibility >= cfg.credible_min_score and abuse_risk < 30.0:
        assessment = "CREDIBLE"
    else:
        # Genuine victim with no screenshots or first-time reporter: NEVER classified as fake!
        assessment = "LOW_CONFIDENCE"
        reason_codes.append("ASSESSMENT_AWAITING_INDEPENDENT_CORROBORATION")

    # Strict Cap: Suspicious or Coordinated Abuse reports are hard-capped to <= 25.0 credibility
    if assessment in ("SUSPICIOUS", "POTENTIAL_COORDINATED_ABUSE"):
        credibility_score = max(0.0, min(25.0, raw_credibility))
    else:
        credibility_score = max(0.0, min(100.0, raw_credibility))

    # --- Confidence Level ---
    if credibility_score >= 70.0 and corr_distinct_reps >= 3 and ev_has:
        confidence_level = "HIGH"
    elif credibility_score >= 40.0 and abuse_risk < 40.0:
        confidence_level = "MEDIUM"
    else:
        confidence_level = "LOW"

    # Breakdown mapping for explainable UI / audit inspection
    breakdown = {
        "evidence_quality": round(evidence_points, 1),
        "independent_corroboration": round(corroboration_points, 1),
        "description_quality": round(description_points, 1),
        "reporter_reliability": round(reporter_points, 1),
        "behavioral_consistency": round(behavior_points, 1)
    }

    return TrustScoreResult(
        credibility_score=round(credibility_score, 1),
        abuse_risk_score=round(abuse_risk, 1),
        confidence_level=confidence_level,
        assessment=assessment,
        reason_codes=list(dict.fromkeys(reason_codes)),
        breakdown=breakdown,
        summary_verdict_compatible="KNOWN_SCAM" if (assessment == "CREDIBLE" and corr_distinct_reps >= 3) else "SUSPICIOUS"
    )
