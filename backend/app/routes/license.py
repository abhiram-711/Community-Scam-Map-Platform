"""
Licensing Route: GET /license, POST /license
Enables status checks and real-time license renewal without restarting the server.
"""
from fastapi import APIRouter, HTTPException, status
from backend.app.schemas import LicensePayload, LicenseStatusResponse
from backend.app.licensing import license_manager

router = APIRouter(tags=["License"])

@router.get("/license", response_model=LicenseStatusResponse)
def get_license_status():
    """Returns current active license status."""
    info = license_manager.get_status()
    return LicenseStatusResponse(**info)

@router.post("/license", response_model=LicenseStatusResponse)
def upload_license(payload: LicensePayload):
    """
    Upload and install a renewed or updated license.
    Instantly restores server operations without restart if valid.
    """
    lic_dict = {
        "licensee": payload.licensee,
        "expires_at": payload.expires_at,
        "signature": payload.signature
    }
    
    is_valid, reason = license_manager.load_license(lic_dict)
    
    if not is_valid and "signature" in reason.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "INVALID_SIGNATURE", "message": reason}
        )

    info = license_manager.get_status()
    return LicenseStatusResponse(**info)
