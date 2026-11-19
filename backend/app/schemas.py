"""
Pydantic schemas for request and response validation.
Adheres strictly to the Student Brief / PRD specifications.
"""
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field

# --- Reports ---
class ReportCreate(BaseModel):
    report_id: Optional[str] = None
    occurred_at: str
    reported_at: Optional[str] = None
    reporter_id: str
    ip_prefix: str
    channel: str
    scam_type: str
    identifier_type: str
    identifier_value: str
    pincode: str
    locality: Optional[str] = None
    city: Optional[str] = None
    note: Optional[str] = None
    has_screenshot: Optional[bool] = False
    amount_lost_inr: Optional[float] = 0.0
    # Dual Image Evidence (Payment receipt + Communication proof)
    payment_screenshot: Optional[str] = None
    communication_screenshot: Optional[str] = None

class ReportResponse(BaseModel):
    report_id: str
    case_id: str
    merged: bool
    credibility_score: Optional[float] = None
    abuse_risk_score: Optional[float] = None
    assessment: Optional[str] = None
    confidence_level: Optional[str] = None
    trust_rank: Optional[str] = None
    reason_codes: List[str] = Field(default_factory=list)
    inconsistencies: List[str] = Field(default_factory=list)
    evidence_quality_score: Optional[float] = None

# --- Lookup ---
class EvidenceItem(BaseModel):
    occurred_at: str
    channel: str
    scam_type: str
    pincode: str

class LookupResponse(BaseModel):
    verdict: str  # KNOWN_SCAM, SUSPICIOUS, NO_REPORTS, VERIFIED_BUSINESS
    report_count: int
    distinct_reporters: int
    first_seen: Optional[str] = None
    last_seen: Optional[str] = None
    scam_type: Optional[str] = None
    display_value: str
    evidence: List[EvidenceItem] = []
    challenged: bool = False
    # User-facing classification rank requested: UNVERIFIED, LIKELY_SCAM, MOST_LIKELY_SCAM
    rank: Optional[str] = None
    user_facing_verdict: Optional[str] = None
    # Additional assistive fields for UI clarity (doesn't violate extra field allowance)
    entity_name: Optional[str] = None
    confidence_score: Optional[float] = None
    safety_advice: Optional[str] = None

# --- Map ---
class MapCluster(BaseModel):
    pincode: str
    locality: str
    city: str
    count: int
    top_scam_type: str
    scam_breakdown: Dict[str, int] = Field(default_factory=dict)
    severity: str  # CRIT, HIGH, MED
    lat: float
    lng: float

class MapResponse(BaseModel):
    clusters: List[MapCluster]

# --- Alerts ---
class AlertItem(BaseModel):
    type: str  # SPIKE or NEW_TYPE
    pincode: str
    window: str = "24h"
    count: Optional[int] = None
    baseline_per_day: Optional[float] = None
    scam_type: Optional[str] = None

class AlertsResponse(BaseModel):
    alerts: List[AlertItem]

# --- Challenges ---
class ChallengeCreate(BaseModel):
    identifier_type: str
    identifier_value: str
    claimant_name: str
    contact_email: str
    proof_note: str

class ChallengeResponse(BaseModel):
    challenge_id: str
    status: str

# --- License ---
class LicensePayload(BaseModel):
    licensee: str
    expires_at: str
    signature: str

class LicenseStatusResponse(BaseModel):
    licensee: Optional[str] = None
    expires_at: Optional[str] = None
    valid: bool
    status: str
    reason: Optional[str] = None
