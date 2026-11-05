"""
Complaint Verification Package for Community Scam Map.
Intelligent Fake vs. Genuine Complaint Detection Engine.
"""
from backend.app.verification.config import VerificationConfig
from backend.app.verification.scoring_engine import calculate_trust_score, TrustScoreResult
from backend.app.verification.corroboration import calculate_independent_corroboration, CorroborationResult
from backend.app.verification.evidence_analyzer import analyze_evidence, EvidenceAnalysisResult
from backend.app.verification.nlp_analyzer import analyze_complaint_description, NLPAnalysisResult
from backend.app.verification.abuse_detector import detect_abuse_patterns, AbuseAnalysisResult

__all__ = [
    "VerificationConfig",
    "calculate_trust_score",
    "TrustScoreResult",
    "calculate_independent_corroboration",
    "CorroborationResult",
    "analyze_evidence",
    "EvidenceAnalysisResult",
    "analyze_complaint_description",
    "NLPAnalysisResult",
    "detect_abuse_patterns",
    "AbuseAnalysisResult",
]
