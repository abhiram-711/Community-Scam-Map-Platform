"""
Configuration and Configurable Weights for the Complaint Verification Engine.
Allows tuning weights, thresholds, and detection sensitivities via environment or code.
"""
import os
from dataclasses import dataclass

@dataclass
class VerificationConfig:
    # Configurable trust score component weights (Sum = 100.0)
    evidence_weight: float = float(os.getenv("VERIFY_WEIGHT_EVIDENCE", "30.0"))
    corroboration_weight: float = float(os.getenv("VERIFY_WEIGHT_CORROBORATION", "25.0"))
    description_weight: float = float(os.getenv("VERIFY_WEIGHT_DESCRIPTION", "15.0"))
    reporter_weight: float = float(os.getenv("VERIFY_WEIGHT_REPORTER", "15.0"))
    behavior_weight: float = float(os.getenv("VERIFY_WEIGHT_BEHAVIOR", "15.0"))

    # Scoring & Assessment Thresholds
    credible_min_score: float = float(os.getenv("VERIFY_CREDIBLE_MIN_SCORE", "65.0"))
    abuse_risk_critical: float = float(os.getenv("VERIFY_ABUSE_CRITICAL", "60.0"))
    abuse_risk_moderate: float = float(os.getenv("VERIFY_ABUSE_MODERATE", "40.0"))
    
    # Public lookup safety criteria
    min_distinct_reporters_for_known_scam: int = int(os.getenv("VERIFY_MIN_DISTINCT_REPORTERS", "3"))
    min_distinct_subnets_for_known_scam: int = int(os.getenv("VERIFY_MIN_DISTINCT_SUBNETS", "2"))

    # Abuse detection parameters
    burst_window_minutes: int = int(os.getenv("VERIFY_BURST_WINDOW_MINUTES", "15"))
    burst_count_threshold: int = int(os.getenv("VERIFY_BURST_COUNT_THRESHOLD", "6"))
    subnet_concentration_ratio: float = float(os.getenv("VERIFY_SUBNET_CONCENTRATION_RATIO", "0.60"))
    text_duplicate_similarity_threshold: float = float(os.getenv("VERIFY_TEXT_DUP_SIMILARITY", "0.78"))

    # Optional LLM integration flags
    llm_enabled: bool = os.getenv("LLM_VERIFICATION_ENABLED", "false").lower() in ("true", "1", "yes")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "gemini-1.5-flash")

# Default global instance
default_config = VerificationConfig()
