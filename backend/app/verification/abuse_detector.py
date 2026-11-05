"""
Abuse, Sybil, and Coordinated Campaign Detection Module.
Differentiates between:
- Malicious report-bombing (e.g. 40 friends attacking a competitor bakery)
- Sybil fake accounts (e.g. 22 accounts created on 1 Wi-Fi)
- Self-duplication (1 user reporting 6 times)
- Genuine scam spikes (many independent victims reporting a live scam campaign)
- Copy-pasted complaint templates
"""
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from backend.app.verification.config import default_config

def _to_aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt

@dataclass
class AbuseAnalysisResult:
    abuse_risk_score: float  # 0.0 to 100.0
    is_burst_anomaly: bool
    is_report_bombing: bool
    is_fake_accounts_cluster: bool
    is_self_duplication: bool
    is_genuine_spike: bool
    is_duplicate_narrative: bool
    burst_count_recent: int
    subnet_concentration: float
    reasons: List[str] = field(default_factory=list)

def detect_abuse_patterns(
    identifier: str,
    incoming_reporter_id: str,
    incoming_ip_prefix: str,
    incoming_note: Optional[str],
    incoming_timestamp: Optional[datetime],
    existing_reports: List[Any],
    is_verified_business: bool = False,
    has_active_challenge: bool = False
) -> AbuseAnalysisResult:
    """
    Analyzes multi-dimensional signals across timing, network subnets, text similarity,
    and target attributes to compute abuse risk (0.0 to 100.0).
    Distinguishes malicious bursts from genuine multi-victim scam campaigns.
    """
    now = _to_aware(incoming_timestamp) or datetime.now(timezone.utc)
    reasons = []
    abuse_score = 0.0

    if not existing_reports:
        # First report for this identifier
        return AbuseAnalysisResult(
            abuse_risk_score=0.0,
            is_burst_anomaly=False,
            is_report_bombing=False,
            is_fake_accounts_cluster=False,
            is_self_duplication=False,
            is_genuine_spike=False,
            is_duplicate_narrative=False,
            burst_count_recent=1,
            subnet_concentration=0.0,
            reasons=["ABUSE_FIRST_SEEN_CLEAN"]
        )

    # 1. Self-Duplication Check (Scenario C)
    same_reporter_reports = [
        r for r in existing_reports
        if (getattr(r, "reporter_id", None) or (r.get("reporter_id") if isinstance(r, dict) else None)) == incoming_reporter_id
    ]
    is_self_dup = len(same_reporter_reports) > 0
    if is_self_dup:
        dup_count = len(same_reporter_reports) + 1
        abuse_score += min(35.0, dup_count * 10.0)
        reasons.append(f"ABUSE_SELF_DUPLICATION_SUBMISSION_{dup_count}")

    # 2. Timing and Burst Analysis (Scenario A & D)
    cutoff = now - timedelta(minutes=default_config.burst_window_minutes)
    recent_reports = [
        r for r in existing_reports
        if _to_aware(getattr(r, "occurred_at", None) or (r.get("occurred_at") if isinstance(r, dict) else None)) and
           _to_aware(getattr(r, "occurred_at", None) or (r.get("occurred_at") if isinstance(r, dict) else None)) >= cutoff
    ]
    burst_count = len(recent_reports) + 1  # Including incoming

    is_burst = burst_count >= default_config.burst_count_threshold

    # 3. Subnet Concentration Analysis (Scenario B)
    all_reports_pool = list(existing_reports)
    all_ip_prefixes = [
        getattr(r, "ip_prefix", None) or (r.get("ip_prefix") if isinstance(r, dict) else None)
        for r in all_reports_pool
    ]
    all_ip_prefixes.append(incoming_ip_prefix)
    all_ip_prefixes = [ip for ip in all_ip_prefixes if ip]

    ip_counts: Dict[str, int] = {}
    for ip in all_ip_prefixes:
        ip_counts[ip] = ip_counts.get(ip, 0) + 1

    total_pool_count = len(all_ip_prefixes)
    max_subnet_count = max(ip_counts.values()) if ip_counts else 1
    subnet_concentration = max_subnet_count / max(1, total_pool_count)

    # Distinct accounts on incoming IP prefix
    reporters_on_this_subnet = set()
    for r in all_reports_pool:
        r_ip = getattr(r, "ip_prefix", None) or (r.get("ip_prefix") if isinstance(r, dict) else None)
        r_rep = getattr(r, "reporter_id", None) or (r.get("reporter_id") if isinstance(r, dict) else None)
        if r_ip == incoming_ip_prefix and r_rep:
            reporters_on_this_subnet.add(r_rep)
    reporters_on_this_subnet.add(incoming_reporter_id)

    # 22 accounts on 1 IP prefix check
    is_fake_accounts_cluster = len(reporters_on_this_subnet) >= 4 and len(ip_counts) <= 2
    if is_fake_accounts_cluster:
        abuse_score += 45.0
        reasons.append(
            f"ABUSE_SUBNET_CLUSTERING: {len(reporters_on_this_subnet)} distinct accounts originate from subnet {incoming_ip_prefix}"
        )

    # 4. Text Duplication / Template Check (Scenario E)
    is_duplicate_narrative = False
    if incoming_note and len(incoming_note.strip()) >= 15:
        norm_incoming = " ".join(incoming_note.strip().lower().split())
        for r in existing_reports:
            r_note = getattr(r, "note", None) or (r.get("note") if isinstance(r, dict) else None)
            if r_note and len(r_note.strip()) >= 15:
                norm_prior = " ".join(r_note.strip().lower().split())
                if norm_incoming == norm_prior:
                    is_duplicate_narrative = True
                    abuse_score += 25.0
                    reasons.append("ABUSE_EXACT_DUPLICATE_COMPLAINT_TEXT")
                    break

    # 5. Differentiating Report Bombing (Scenario A) vs Genuine Scam Spike (Scenario D)
    is_report_bombing = False
    is_genuine_spike = False

    if is_burst:
        # Check geographic & network diversity during burst
        recent_ips = set(
            getattr(r, "ip_prefix", None) or (r.get("ip_prefix") if isinstance(r, dict) else None)
            for r in recent_reports if getattr(r, "ip_prefix", None) or (r.get("ip_prefix") if isinstance(r, dict) else None)
        )
        recent_ips.add(incoming_ip_prefix)

        recent_pincodes = set(
            getattr(r, "pincode", None) or (r.get("pincode") if isinstance(r, dict) else None)
            for r in recent_reports if getattr(r, "pincode", None) or (r.get("pincode") if isinstance(r, dict) else None)
        )

        has_diverse_receipts = any(
            getattr(r, "extracted_utr", None) or (r.get("extracted_utr") if isinstance(r, dict) else None)
            for r in recent_reports
        )

        # Condition for Report Bombing (Attack):
        # High burst concentration, low subnet diversity, targeting a verified business or templated notes
        if (
            is_verified_business or
            has_active_challenge or
            (len(recent_ips) <= 2 and burst_count >= 6) or
            is_duplicate_narrative
        ):
            is_report_bombing = True
            abuse_score += 40.0
            reasons.append(
                f"ABUSE_REPORT_BOMBING: Sudden burst of {burst_count} reports targeting entity with low independence"
            )
        # Condition for Genuine Scam Spike:
        # High burst, BUT reports come from diverse IP prefixes, distinct geographic areas, and different people
        elif len(recent_ips) >= 3 and len(recent_pincodes) >= 2:
            is_genuine_spike = True
            # Genuine spikes DO NOT add abuse score!
            reasons.append(
                f"GENUINE_SCAM_SPIKE: Fast-moving multi-victim campaign detected across {len(recent_ips)} subnets and {len(recent_pincodes)} areas"
            )
        else:
            # Ambiguous burst: moderate abuse risk
            abuse_score += 20.0
            reasons.append(f"ABUSE_UNVERIFIED_REPORT_BURST_{burst_count}")

    # 6. Attacking a Verified Business
    if is_verified_business:
        abuse_score += 25.0
        reasons.append("ABUSE_ATTACK_ON_VERIFIED_BUSINESS")

    # Clamp abuse score between 0.0 and 100.0
    final_abuse_score = max(0.0, min(100.0, abuse_score))

    return AbuseAnalysisResult(
        abuse_risk_score=round(final_abuse_score, 1),
        is_burst_anomaly=is_burst,
        is_report_bombing=is_report_bombing,
        is_fake_accounts_cluster=is_fake_accounts_cluster,
        is_self_duplication=is_self_dup,
        is_genuine_spike=is_genuine_spike,
        is_duplicate_narrative=is_duplicate_narrative,
        burst_count_recent=burst_count,
        subnet_concentration=round(subnet_concentration, 2),
        reasons=reasons
    )
