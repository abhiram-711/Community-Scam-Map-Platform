"""
Area-Level Scam Alerts Engine.
Implements exact SPIKE and NEW_TYPE detection rules per PRD Appendix A.
Only counts valid, accepted reports to prevent fake report manipulation from triggering false alerts.
"""
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models import Report

def make_aware(dt: Optional[datetime]) -> datetime:
    if dt is None:
        return datetime.now(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt

def compute_area_alerts(db: Session, pincode: str, reference_time: Optional[datetime] = None) -> List[Dict[str, Any]]:
    """
    Computes alerts for an area:
    - SPIKE: reports in last 24h >= 2x daily average of previous 7 days, and count >= 5.
    - NEW_TYPE: a scam type reported in last 24h not seen in that area in previous 30 days.
    """
    clean_pincode = str(pincode).strip()
    now = make_aware(reference_time)
    
    t_24h_ago = now - timedelta(hours=24)
    t_7d_ago = now - timedelta(days=8) # 7 days prior to the last 24h
    t_30d_ago = now - timedelta(days=31) # 30 days prior to the last 24h
    
    # Retrieve all accepted reports for this pincode
    reports = db.query(Report).filter(
        Report.pincode == clean_pincode,
        Report.is_accepted == True
    ).all()
    
    # Partition into time windows safely with timezone awareness
    last_24h_reports = [r for r in reports if make_aware(r.occurred_at) >= t_24h_ago]
    prev_7d_reports = [r for r in reports if t_7d_ago <= make_aware(r.occurred_at) < t_24h_ago]
    prev_30d_reports = [r for r in reports if t_30d_ago <= make_aware(r.occurred_at) < t_24h_ago]
    
    alerts: List[Dict[str, Any]] = []
    
    # 1. Check SPIKE alert
    count_24h = len(last_24h_reports)
    if count_24h >= 5:
        count_prev_7d = len(prev_7d_reports)
        baseline_per_day = round(count_prev_7d / 7.0, 2)
        
        # Trigger if >= 2x daily average (or if baseline is 0 and we have >= 5)
        if baseline_per_day == 0 or (count_24h >= (2.0 * baseline_per_day)):
            alerts.append({
                "type": "SPIKE",
                "pincode": clean_pincode,
                "window": "24h",
                "count": count_24h,
                "baseline_per_day": baseline_per_day
            })
            
    # 2. Check NEW_TYPE alert
    # Scam types in last 24h
    types_24h = set(r.scam_type for r in last_24h_reports if r.scam_type)
    # Scam types seen in previous 30 days
    types_prev_30d = set(r.scam_type for r in prev_30d_reports if r.scam_type)
    
    for stype in sorted(types_24h):
        if stype not in types_prev_30d:
            alerts.append({
                "type": "NEW_TYPE",
                "pincode": clean_pincode,
                "scam_type": stype,
                "window": "24h"
            })
            
    return alerts
