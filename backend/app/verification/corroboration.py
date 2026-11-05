"""
Independent Reporter Corroboration Module.
Calculates multi-party corroboration metrics, distinct reporter counts,
subnet independence, and detects coordinated cluster attacks.
Strictly adheres to privacy rules: never leaks reporter IDs or IP prefixes.
"""
from typing import List, Dict, Any, Set, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime, timezone
from backend.app.verification.nlp_analyzer import calculate_text_similarity

@dataclass
class CorroborationResult:
    identifier: str
    total_reports_evaluated: int
    distinct_reporters: int
    distinct_ip_prefixes: int
    repeated_reporter_count: int
    shared_subnet_clusters: int
    similar_narrative_clusters: int
    independent_evidence_count: int  # Distinct valid UTRs or receipts
    independence_confidence_score: float  # 0.0 to 1.0
    corroboration_score: float  # 0.0 to 25.0
    coordinated_signals_detected: bool
    reason_codes: List[str] = field(default_factory=list)

def calculate_independent_corroboration(
    identifier: str,
    reports: List[Any]
) -> CorroborationResult:
    """
    Evaluates corroboration for an identifier across submitted reports:
    - Groups reports by normalized identifier.
    - Counts distinct reporters (ensures 1 user submitting 6 times counts as 1).
    - Checks subnet diversity (shared IP prefixes).
    - Checks for copy-paste / template similarities across distinct reporters.
    - Measures independent evidence corroboration (different UTRs).
    - Returns an independence confidence score (0.0 to 1.0) and corroboration score (0.0 to 25.0).
    """
    if not reports:
        return CorroborationResult(
            identifier=identifier,
            total_reports_evaluated=0,
            distinct_reporters=0,
            distinct_ip_prefixes=0,
            repeated_reporter_count=0,
            shared_subnet_clusters=0,
            similar_narrative_clusters=0,
            independent_evidence_count=0,
            independence_confidence_score=1.0,
            corroboration_score=0.0,
            coordinated_signals_detected=False,
            reason_codes=["CORR_NO_REPORTS"]
        )

    # 1. Filter reports for this identifier (handle ORM objects or dicts)
    clean_reports = []
    for r in reports:
        r_id_val = getattr(r, "normalized_value", None) or (r.get("normalized_value") if isinstance(r, dict) else None)
        if not r_id_val or r_id_val == identifier:
            clean_reports.append(r)

    total_count = len(clean_reports)
    if total_count == 0:
        return CorroborationResult(
            identifier=identifier,
            total_reports_evaluated=0,
            distinct_reporters=0,
            distinct_ip_prefixes=0,
            repeated_reporter_count=0,
            shared_subnet_clusters=0,
            similar_narrative_clusters=0,
            independent_evidence_count=0,
            independence_confidence_score=1.0,
            corroboration_score=0.0,
            coordinated_signals_detected=False,
            reason_codes=["CORR_NO_REPORTS"]
        )

    # 2. Extract reporters and check repeats
    reporter_counts: Dict[str, int] = {}
    ip_prefix_counts: Dict[str, int] = {}
    distinct_utrs: Set[str] = set()
    notes: List[str] = []

    for r in clean_reports:
        rep_id = getattr(r, "reporter_id", None) or (r.get("reporter_id") if isinstance(r, dict) else None) or "unknown"
        ip = getattr(r, "ip_prefix", None) or (r.get("ip_prefix") if isinstance(r, dict) else None) or "0.0.0"
        utr = getattr(r, "extracted_utr", None) or (r.get("extracted_utr") if isinstance(r, dict) else None)
        note = getattr(r, "note", None) or (r.get("note") if isinstance(r, dict) else None)

        reporter_counts[rep_id] = reporter_counts.get(rep_id, 0) + 1
        ip_prefix_counts[ip] = ip_prefix_counts.get(ip, 0) + 1
        if utr and len(str(utr).strip()) == 12:
            distinct_utrs.add(str(utr).strip())
        if note and len(str(note).strip()) >= 15:
            notes.append(str(note).strip())

    distinct_reporters_count = len(reporter_counts)
    distinct_ips_count = len(ip_prefix_counts)
    repeated_reporters = sum(1 for c in reporter_counts.values() if c > 1)

    # 3. Detect Shared Subnet Clusters (e.g. 22 accounts on 1 IP prefix)
    shared_subnet_clusters = 0
    max_subnet_cluster_size = max(ip_prefix_counts.values()) if ip_prefix_counts else 0
    if max_subnet_cluster_size >= 3 and distinct_ips_count == 1:
        shared_subnet_clusters += 1
    elif max_subnet_cluster_size >= 5:
        shared_subnet_clusters += 1

    # 4. Detect Similar Narrative Clusters across different reporters
    similar_narrative_clusters = 0
    if len(notes) >= 2:
        for i in range(len(notes)):
            for j in range(i + 1, min(len(notes), i + 10)):
                if calculate_text_similarity(notes[i], notes[j]) >= 0.75:
                    similar_narrative_clusters += 1
                    break

    # 5. Calculate Independence Confidence Score (0.0 to 1.0)
    # Starts at 1.0; penalized by subnet concentration, narrative duplication, and single-reporter domination
    independence = 1.0
    reason_codes = []

    # Penalty for high concentration on single IP prefix
    if distinct_reporters_count > 1:
        subnet_diversity_ratio = distinct_ips_count / distinct_reporters_count
        if subnet_diversity_ratio < 0.25 and distinct_reporters_count >= 5:
            # e.g., 22 accounts on 1 IP -> ratio ~ 0.04
            independence *= 0.25
            reason_codes.append("CORR_EXTREME_SUBNET_CONCENTRATION")
        elif subnet_diversity_ratio < 0.50 and distinct_reporters_count >= 3:
            independence *= 0.60
            reason_codes.append("CORR_MODERATE_SUBNET_CONCENTRATION")

    # Penalty for templated / copy-pasted text across distinct reporters
    if similar_narrative_clusters >= 2 and distinct_reporters_count >= 3:
        narrative_dup_ratio = similar_narrative_clusters / distinct_reporters_count
        if narrative_dup_ratio >= 0.3:
            independence *= 0.40
            reason_codes.append("CORR_TEMPLATED_DESCRIPTIONS_DETECTED")

    # Coordinated signals check
    coordinated_detected = (
        (distinct_reporters_count >= 5 and distinct_ips_count == 1) or
        (similar_narrative_clusters >= 3 and distinct_ips_count <= 2 and total_count >= 6) or
        (independence < 0.40)
    )

    if coordinated_detected:
        reason_codes.append("CORR_COORDINATED_CLUSTER_FLAGGED")

    # 6. Calculate Corroboration Score (0.0 to 25.0)
    # Genuine corroboration scales with distinct independent reporters & independent evidence
    score = 0.0
    if distinct_reporters_count == 1:
        score = 5.0
        reason_codes.append("CORR_SINGLE_REPORTER")
    elif distinct_reporters_count == 2:
        score = 12.0 * independence
        reason_codes.append("CORR_TWO_REPORTERS")
    elif distinct_reporters_count >= 3:
        if distinct_ips_count >= 2:
            score = 20.0 * independence
            reason_codes.append("CORR_THREE_PLUS_INDEPENDENT_REPORTERS")
        else:
            # 3+ accounts, but all on 1 IP prefix!
            score = 10.0 * independence
            reason_codes.append("CORR_THREE_PLUS_REPORTERS_SINGLE_SUBNET")

    # Evidence diversity bonus: multiple distinct banking UTRs to this receiver
    if len(distinct_utrs) >= 2:
        score += min(5.0, len(distinct_utrs) * 2.5)
        reason_codes.append(f"CORR_MULTI_UTR_CONFIRMED_{len(distinct_utrs)}")

    # External intelligence database corroboration (e.g. CERT-In / I4C verified alerts)
    from backend.app.verified_data import EXTERNAL_SCAM_DATABASE
    if identifier in EXTERNAL_SCAM_DATABASE:
        score = max(score, 25.0)
        reason_codes.append(f"CORR_EXTERNAL_INTELLIGENCE_CONFIRMED: {EXTERNAL_SCAM_DATABASE[identifier]}")

    corroboration_score = max(0.0, min(25.0, score))

    return CorroborationResult(
        identifier=identifier,
        total_reports_evaluated=total_count,
        distinct_reporters=distinct_reporters_count,
        distinct_ip_prefixes=distinct_ips_count,
        repeated_reporter_count=repeated_reporters,
        shared_subnet_clusters=shared_subnet_clusters,
        similar_narrative_clusters=similar_narrative_clusters,
        independent_evidence_count=len(distinct_utrs),
        independence_confidence_score=round(independence, 2),
        corroboration_score=round(corroboration_score, 1),
        coordinated_signals_detected=coordinated_detected,
        reason_codes=reason_codes
    )
