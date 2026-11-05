"""
Reporter Reputation and Reliability Module.
Evaluates historical reporting accuracy while treating new users neutrally.
Prevents Sybil spammers from self-elevating reputation through volume alone.
"""
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from sqlalchemy.orm import Session
from backend.app.models import Report

@dataclass
class ReporterReputationResult:
    reporter_id: str
    reliability_score: float  # 0.0 to 15.0
    total_past_reports: int
    corroborated_past_reports: int
    rejected_past_reports: int
    is_new_reporter: bool
    reputation_tier: str  # NEUTRAL, ESTABLISHED, UNRELIABLE

def evaluate_reporter_reputation(
    db: Session,
    reporter_id: str,
    current_target_value: Optional[str] = None
) -> ReporterReputationResult:
    """
    Computes a reporter's credibility score (0.0 to 15.0):
    - New reporters are given a neutral baseline (7.5 / 15.0).
    - Reputation only increases when past reports are corroborated by independent victims.
    - Repeated spam or rejected reports reduce score toward 0.0.
    """
    if not db or not reporter_id:
        return ReporterReputationResult(
            reporter_id=reporter_id or "anonymous",
            reliability_score=7.5,
            total_past_reports=0,
            corroborated_past_reports=0,
            rejected_past_reports=0,
            is_new_reporter=True,
            reputation_tier="NEUTRAL"
        )

    # Query prior reports by this reporter
    past_reports = db.query(Report).filter(Report.reporter_id == reporter_id).all()

    if not past_reports:
        # New user: strictly neutral baseline
        return ReporterReputationResult(
            reporter_id=reporter_id,
            reliability_score=7.5,
            total_past_reports=0,
            corroborated_past_reports=0,
            rejected_past_reports=0,
            is_new_reporter=True,
            reputation_tier="NEUTRAL"
        )

    total_past = len(past_reports)
    rejected_count = sum(1 for r in past_reports if not r.is_accepted or r.trust_rank == "REJECTED")
    accepted_reports = [r for r in past_reports if r.is_accepted and r.trust_rank != "REJECTED"]
    
    # Measure how many past reports were corroborated by others
    corroborated_count = 0
    for r in accepted_reports:
        other_reports = db.query(Report).filter(
            Report.normalized_value == r.normalized_value,
            Report.reporter_id != reporter_id,
            Report.is_accepted == True
        ).count()
        if other_reports >= 2:
            corroborated_count += 1

    # Base neutral
    score = 7.5

    # Reputation growth requires independent corroboration
    if corroborated_count >= 1:
        score += min(7.5, corroborated_count * 2.5)  # Can reach 15.0

    # Penalize for past rejected / abusive reports
    if rejected_count > 0:
        score -= min(7.5, rejected_count * 3.0)

    # Clamp between 0.0 and 15.0
    final_score = max(0.0, min(15.0, score))

    if final_score >= 11.0:
        tier = "ESTABLISHED"
    elif final_score <= 4.0:
        tier = "UNRELIABLE"
    else:
        tier = "NEUTRAL"

    return ReporterReputationResult(
        reporter_id=reporter_id,
        reliability_score=round(final_score, 1),
        total_past_reports=total_past,
        corroborated_past_reports=corroborated_count,
        rejected_past_reports=rejected_count,
        is_new_reporter=False,
        reputation_tier=tier
    )
