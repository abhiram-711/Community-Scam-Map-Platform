"""
SQLAlchemy ORM models for Community Scam Map.
Adheres strictly to privacy principles: no personal identities, addresses, or phone numbers of reporters stored.
"""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Index
from backend.app.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    report_id = Column(String(64), unique=True, index=True, nullable=False)
    case_id = Column(String(64), index=True, nullable=False)
    
    occurred_at = Column(DateTime, nullable=False)
    reported_at = Column(DateTime, default=utc_now, nullable=False)
    
    # Privacy-preserving signals
    reporter_id = Column(String(64), index=True, nullable=False)
    ip_prefix = Column(String(32), index=True, nullable=False)
    
    channel = Column(String(64), nullable=False)
    scam_type = Column(String(64), nullable=False)
    
    identifier_type = Column(String(32), index=True, nullable=False)
    identifier_value = Column(String(255), nullable=False)
    normalized_value = Column(String(255), index=True, nullable=False)
    masked_display_value = Column(String(255), nullable=False)
    
    # Area-level location only
    pincode = Column(String(16), index=True, nullable=False)
    locality = Column(String(128), nullable=True)
    city = Column(String(64), nullable=True)
    
    # Sanitized content & evidence flags
    note = Column(Text, nullable=True)
    has_screenshot = Column(Boolean, default=False)
    amount_lost_inr = Column(Float, default=0.0)
    
    # Dual Image Evidence & Extracted Metadata
    payment_screenshot = Column(Text, nullable=True)
    communication_screenshot = Column(Text, nullable=True)
    extracted_utr = Column(String(64), nullable=True)
    
    # Trust engine & Verification evaluation
    is_accepted = Column(Boolean, default=True)
    is_merged = Column(Boolean, default=False)
    trust_score = Column(Float, default=1.0)
    trust_rank = Column(String(32), default="UNVERIFIED") # REJECTED, UNVERIFIED, LIKELY_SCAM, MOST_LIKELY_SCAM
    trust_reason = Column(String(255), default="Standard submission")
    trust_details = Column(Text, nullable=True)
    
    # Advanced Complaint Verification Engine fields (0 - 100 scale & Explainability)
    credibility_score = Column(Float, default=50.0)
    abuse_risk_score = Column(Float, default=0.0)
    confidence_level = Column(String(32), default="LOW") # LOW, MEDIUM, HIGH
    assessment = Column(String(64), default="LOW_CONFIDENCE") # CREDIBLE, SUSPICIOUS, LOW_CONFIDENCE, POTENTIAL_COORDINATED_ABUSE, NEEDS_REVIEW
    reason_codes = Column(Text, nullable=True)
    evidence_quality_score = Column(Float, default=0.0)
    nlp_detected_category = Column(String(64), nullable=True)
    
    created_at = Column(DateTime, default=utc_now)

    __table_args__ = (
        Index("ix_reports_norm_occurred", "normalized_value", "occurred_at"),
        Index("ix_reports_pincode_occurred", "pincode", "occurred_at"),
    )


class IdentifierSummary(Base):
    __tablename__ = "identifier_summaries"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    identifier_type = Column(String(32), nullable=False)
    normalized_value = Column(String(255), unique=True, index=True, nullable=False)
    case_id = Column(String(64), index=True, nullable=False)
    
    raw_report_count = Column(Integer, default=0)
    accepted_report_count = Column(Integer, default=0)
    distinct_reporters = Column(Integer, default=0)
    
    first_seen = Column(DateTime, nullable=True)
    last_seen = Column(DateTime, nullable=True)
    primary_scam_type = Column(String(64), default="other")
    
    # Verdict: KNOWN_SCAM, SUSPICIOUS, NO_REPORTS, VERIFIED_BUSINESS
    verdict = Column(String(32), default="NO_REPORTS", nullable=False)
    # User-facing rank: Unverified (2-4), Likely Scam (4-7), Most Likely Scam (7+)
    trust_rank = Column(String(32), default="UNVERIFIED", nullable=False)
    user_facing_verdict = Column(String(64), default="No Reports Found", nullable=False)
    confidence_score = Column(Float, default=0.0)
    
    is_challenged = Column(Boolean, default=False)
    active_challenge_id = Column(String(64), nullable=True)
    is_verified_business = Column(Boolean, default=False)
    verified_business_name = Column(String(128), nullable=True)
    
    # Advanced Complaint Verification Engine fields
    independence_score = Column(Float, default=1.0)
    coordinated_abuse_detected = Column(Boolean, default=False)
    internal_assessment = Column(String(64), default="LOW_CONFIDENCE")
    
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class Challenge(Base):
    __tablename__ = "challenges"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    challenge_id = Column(String(64), unique=True, index=True, nullable=False)
    
    identifier_type = Column(String(32), nullable=False)
    identifier_value = Column(String(255), nullable=False)
    normalized_value = Column(String(255), index=True, nullable=False)
    
    claimant_name = Column(String(128), nullable=False)
    contact_email = Column(String(128), nullable=False)
    proof_note = Column(Text, nullable=False)
    
    # status: under_review, approved, rejected
    status = Column(String(32), default="under_review", nullable=False)
    
    created_at = Column(DateTime, default=utc_now)
    reviewed_at = Column(DateTime, nullable=True)
    resolution_note = Column(Text, nullable=True)


class ModerationAudit(Base):
    __tablename__ = "moderation_audits"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    action = Column(String(64), nullable=False)
    target_type = Column(String(32), nullable=False)
    target_id = Column(String(64), nullable=False)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)


class AdminAccessRequest(Base):
    __tablename__ = "admin_access_requests"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    status = Column(String(32), default="pending", nullable=False)  # pending, approved, rejected
    role = Column(String(32), default="moderator", nullable=False)  # super_admin, moderator
    requested_at = Column(DateTime, default=utc_now)
    reviewed_at = Column(DateTime, nullable=True)
    reviewed_by = Column(String(255), nullable=True)
    attempts_count = Column(Integer, default=1)
    note = Column(Text, nullable=True)
