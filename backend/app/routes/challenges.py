"""
Business Dispute Route: POST /challenges
Allows legitimate businesses or individuals to contest an identifier.
While under review, the identifier is marked challenged: true and can NEVER be KNOWN_SCAM.
"""
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Challenge, IdentifierSummary
from backend.app.schemas import ChallengeCreate, ChallengeResponse
from backend.app.normalization import normalize_identifier, NormalizationError

router = APIRouter(tags=["Challenges"])

@router.post("/challenges", response_model=ChallengeResponse, status_code=status.HTTP_201_CREATED)
def submit_challenge(payload: ChallengeCreate, db: Session = Depends(get_db)):
    # 1. Normalize identifier
    try:
        norm_type, norm_value = normalize_identifier(
            payload.identifier_type, payload.identifier_value
        )
    except NormalizationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": str(e)}
        )

    # 2. Basic email validation
    if not payload.contact_email or "@" not in payload.contact_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "A valid contact email is required for business disputes"}
        )

    challenge_id = f"chal_{uuid.uuid4().hex[:10]}"

    # 3. Create Challenge record
    new_challenge = Challenge(
        challenge_id=challenge_id,
        identifier_type=norm_type,
        identifier_value=payload.identifier_value,
        normalized_value=norm_value,
        claimant_name=payload.claimant_name.strip(),
        contact_email=payload.contact_email.strip(),
        proof_note=payload.proof_note.strip(),
        status="under_review"
    )
    db.add(new_challenge)

    # 4. Update IdentifierSummary to challenged
    summary = db.query(IdentifierSummary).filter(
        IdentifierSummary.normalized_value == norm_value
    ).first()

    if summary:
        summary.is_challenged = True
        summary.active_challenge_id = challenge_id
        # Crucial PRD rule: must NEVER be KNOWN_SCAM while under review
        if summary.verdict == "KNOWN_SCAM":
            summary.verdict = "SUSPICIOUS"
    else:
        # Create summary stub if not yet reported
        summary = IdentifierSummary(
            identifier_type=norm_type,
            normalized_value=norm_value,
            case_id=f"case_{norm_type}_{abs(hash(norm_value)) % 100000000}",
            raw_report_count=0,
            accepted_report_count=0,
            distinct_reporters=0,
            verdict="SUSPICIOUS",
            is_challenged=True,
            active_challenge_id=challenge_id
        )
        db.add(summary)

    db.commit()

    return ChallengeResponse(
        challenge_id=challenge_id,
        status="under_review"
    )
