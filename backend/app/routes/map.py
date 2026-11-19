"""
Scam Map Route: GET /map
Returns area-level clusters within radius and time window.
Anchored strictly to Appendix B geographic points, never a reporter's personal location.
"""
from typing import Optional
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Report
from backend.app.schemas import MapResponse, MapCluster
from backend.app.geo_areas import (
    AREA_DATABASE,
    get_area_by_pincode,
    find_areas_within_radius,
    find_nearest_area,
    resolve_pincode_coordinates
)

router = APIRouter(tags=["Map"])

@router.get("/map/detect-area")
def detect_nearest_area(
    lat: float = Query(..., description="Latitude from GPS"),
    lon: float = Query(..., description="Longitude from GPS")
):
    """Resolve device GPS coordinates to closest officially anchored community area pincode."""
    area = find_nearest_area(lat, lon)
    return {
        "status": "success",
        "pincode": area["pincode"],
        "area": area["area"],
        "city": area["city"],
        "latitude": area["latitude"],
        "longitude": area["longitude"],
        "distance_km": area.get("distance_km", 0.0)
    }


@router.get("/map", response_model=MapResponse)
def get_map_clusters(
    pincode: Optional[str] = Query(None, description="Center PIN code for proximity filter"),
    days: int = Query(7, description="Number of days of history to include (default 7)"),
    radius_km: float = Query(2.0, description="Radius in kilometers (default 2)"),
    db: Session = Depends(get_db)
):
    now = datetime.now(timezone.utc)
    # Ensure naive datetime for reliable SQLite/DB string comparison
    cutoff = (now - timedelta(days=days)).replace(tzinfo=None)

    # Determine which pincodes are eligible
    if pincode and pincode.strip():
        clean_pin = pincode.strip()
        nearby_areas = find_areas_within_radius(clean_pin, radius_km)
        target_pincodes = {a["pincode"]: a for a in nearby_areas}
        # Always ensure queried pin is included
        if clean_pin not in target_pincodes:
            target_pincodes[clean_pin] = resolve_pincode_coordinates(clean_pin)
        reports_query = db.query(Report).filter(
            Report.is_accepted == True,
            Report.pincode.in_(list(target_pincodes.keys()))
        )
    else:
        # All known areas and reports across community
        target_pincodes = dict(AREA_DATABASE)
        reports_query = db.query(Report).filter(
            Report.is_accepted == True
        )

    cutoff_aware = now - timedelta(days=days)

    # Query accepted reports
    reports = reports_query.all()

    # Timezone-aware filtering to prevent month-old reports from appearing on the map
    valid_reports = []
    for r in reports:
        dt = r.occurred_at
        if dt is not None:
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            if dt >= cutoff_aware:
                valid_reports.append(r)

    # Group by pincode
    clusters_by_pin = {}
    for r in valid_reports:
        clusters_by_pin.setdefault(r.pincode, []).append(r)

    clusters = []
    for pin, pin_reports in clusters_by_pin.items():
        area_info = target_pincodes.get(pin) or AREA_DATABASE.get(pin)
        if not area_info:
            sample = pin_reports[0] if pin_reports else None
            area_info = resolve_pincode_coordinates(
                pin,
                fallback_locality=sample.locality if sample else None,
                fallback_city=sample.city if sample else None
            )
            
        count = len(pin_reports)
        
        # Calculate full breakdown of each scam type and count
        scam_counts = {}
        digital_arrest_count = 0
        for r in pin_reports:
            stype = r.scam_type or "other"
            scam_counts[stype] = scam_counts.get(stype, 0) + 1
            if stype == "digital-arrest":
                digital_arrest_count += 1
                
        # Sort breakdown by count descending
        sorted_scam_counts = dict(sorted(scam_counts.items(), key=lambda x: x[1], reverse=True))
        top_scam = list(sorted_scam_counts.keys())[0] if sorted_scam_counts else "other"

        # Severity scale: CRIT, HIGH, MED
        if count >= 10 or digital_arrest_count >= 3:
            severity = "CRIT"
        elif count >= 5:
            severity = "HIGH"
        else:
            severity = "MED"

        clusters.append(MapCluster(
            pincode=pin,
            locality=area_info["area"],
            city=area_info["city"],
            count=count,
            top_scam_type=top_scam,
            scam_breakdown=sorted_scam_counts,
            severity=severity,
            lat=area_info["latitude"],
            lng=area_info["longitude"]
        ))

    # Sort by count descending
    clusters.sort(key=lambda c: c.count, reverse=True)
    return MapResponse(clusters=clusters)
