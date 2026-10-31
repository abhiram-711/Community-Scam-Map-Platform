"""
Area Alerts Route: GET /alerts
Detects SPIKE (doubled volume >= 5) and NEW_TYPE (novel category in 30 days).
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas import AlertsResponse, AlertItem
from backend.app.alerts_engine import compute_area_alerts

router = APIRouter(tags=["Alerts"])

@router.get("/alerts", response_model=AlertsResponse)
def get_alerts(
    pincode: str = Query(..., description="PIN code to check for active community alerts"),
    db: Session = Depends(get_db)
):
    alerts_data = compute_area_alerts(db, pincode)
    items = [AlertItem(**a) for a in alerts_data]
    return AlertsResponse(alerts=items)
