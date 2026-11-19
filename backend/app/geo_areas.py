"""
Area codes and geographic reference data from Appendix B of Community Scam Map PRD.
Never store or return reporter coordinates; map points are always anchored to these official area centers.
"""
from typing import Dict, Any, List, Optional
import math

AREA_DATABASE: Dict[str, Dict[str, Any]] = {
    "560102": {"pincode": "560102", "area": "HSR Layout", "city": "Bengaluru", "latitude": 12.9116, "longitude": 77.6473},
    "560038": {"pincode": "560038", "area": "Indiranagar", "city": "Bengaluru", "latitude": 12.9784, "longitude": 77.6408},
    "560034": {"pincode": "560034", "area": "Koramangala", "city": "Bengaluru", "latitude": 12.9352, "longitude": 77.6245},
    "560066": {"pincode": "560066", "area": "Whitefield", "city": "Bengaluru", "latitude": 12.9698, "longitude": 77.7500},
    "560076": {"pincode": "560076", "area": "BTM Layout", "city": "Bengaluru", "latitude": 12.9166, "longitude": 77.6101},
    "560011": {"pincode": "560011", "area": "Jayanagar", "city": "Bengaluru", "latitude": 12.9299, "longitude": 77.5826},
    "560037": {"pincode": "560037", "area": "Marathahalli", "city": "Bengaluru", "latitude": 12.9591, "longitude": 77.6974},
    "560103": {"pincode": "560103", "area": "Bellandur", "city": "Bengaluru", "latitude": 12.9260, "longitude": 77.6762},
    "560100": {"pincode": "560100", "area": "Electronic City", "city": "Bengaluru", "latitude": 12.8452, "longitude": 77.6602},
    "560078": {"pincode": "560078", "area": "JP Nagar", "city": "Bengaluru", "latitude": 12.9077, "longitude": 77.5851},
    "560003": {"pincode": "560003", "area": "Malleshwaram", "city": "Bengaluru", "latitude": 13.0035, "longitude": 77.5709},
    "560010": {"pincode": "560010", "area": "Rajajinagar", "city": "Bengaluru", "latitude": 12.9915, "longitude": 77.5520},
    "560024": {"pincode": "560024", "area": "Hebbal", "city": "Bengaluru", "latitude": 13.0358, "longitude": 77.5970},
    "560064": {"pincode": "560064", "area": "Yelahanka", "city": "Bengaluru", "latitude": 13.1007, "longitude": 77.5963},
    "560070": {"pincode": "560070", "area": "Banashankari", "city": "Bengaluru", "latitude": 12.9250, "longitude": 77.5468},
    "400050": {"pincode": "400050", "area": "Bandra West", "city": "Mumbai", "latitude": 19.0596, "longitude": 72.8295},
    "110016": {"pincode": "110016", "area": "Hauz Khas", "city": "Delhi", "latitude": 28.5494, "longitude": 77.2001},
    "500081": {"pincode": "500081", "area": "Madhapur", "city": "Hyderabad", "latitude": 17.4486, "longitude": 78.3908},
    "600020": {"pincode": "600020", "area": "Adyar", "city": "Chennai", "latitude": 13.0012, "longitude": 80.2565},
    "411014": {"pincode": "411014", "area": "Viman Nagar", "city": "Pune", "latitude": 18.5679, "longitude": 73.9143},
    "700091": {"pincode": "700091", "area": "Salt Lake Sector V", "city": "Kolkata", "latitude": 22.5790, "longitude": 88.4290},
    "380015": {"pincode": "380015", "area": "Satellite", "city": "Ahmedabad", "latitude": 23.0260, "longitude": 72.5085},
    "302017": {"pincode": "302017", "area": "Malviya Nagar", "city": "Jaipur", "latitude": 26.8570, "longitude": 75.8080},
    "226010": {"pincode": "226010", "area": "Gomti Nagar", "city": "Lucknow", "latitude": 26.8540, "longitude": 80.9990},
    "682030": {"pincode": "682030", "area": "Kakkanad", "city": "Kochi", "latitude": 10.0159, "longitude": 76.3419},
}

def get_area_by_pincode(pincode: str) -> Optional[Dict[str, Any]]:
    clean_pin = str(pincode).strip()
    return AREA_DATABASE.get(clean_pin)

def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great circle distance in kilometers between two points on the earth."""
    R = 6371.0 # Earth's radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2.0) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c

def find_areas_within_radius(center_pincode: str, radius_km: float) -> List[Dict[str, Any]]:
    center = get_area_by_pincode(center_pincode)
    if not center:
        return []
    
    nearby_areas = []
    lat1, lon1 = center["latitude"], center["longitude"]
    for pin, info in AREA_DATABASE.items():
        dist = haversine_distance_km(lat1, lon1, info["latitude"], info["longitude"])
        if dist <= radius_km:
            info_copy = dict(info)
            info_copy["distance_km"] = dist
            nearby_areas.append(info_copy)
            
    nearby_areas.sort(key=lambda x: x["distance_km"])
    return nearby_areas

def find_nearest_area(latitude: float, longitude: float) -> Dict[str, Any]:
    """Find the closest registered geographic area to given coordinates."""
    best_area = None
    min_dist = float("inf")
    for pin, info in AREA_DATABASE.items():
        dist = haversine_distance_km(latitude, longitude, info["latitude"], info["longitude"])
        if dist < min_dist:
            min_dist = dist
            best_area = info
    
    result = dict(best_area) if best_area else dict(AREA_DATABASE["560102"])
    result["distance_km"] = round(min_dist, 2) if best_area else 0.0
    return result

CITY_PREFIXES: Dict[str, Dict[str, Any]] = {
    "11": {"city": "Delhi", "area": "Central Delhi", "lat": 28.6139, "lon": 77.2090},
    "12": {"city": "Haryana / NCR", "area": "Gurugram / Faridabad", "lat": 28.4595, "lon": 77.0266},
    "20": {"city": "Noida / Ghaziabad", "area": "NCR West UP", "lat": 28.5355, "lon": 77.3910},
    "22": {"city": "Lucknow", "area": "Gomti Nagar", "lat": 26.8467, "lon": 80.9462},
    "30": {"city": "Jaipur", "area": "Malviya Nagar", "lat": 26.9124, "lon": 75.7873},
    "38": {"city": "Ahmedabad", "area": "Satellite", "lat": 23.0225, "lon": 72.5714},
    "40": {"city": "Mumbai", "area": "Mumbai Suburbs", "lat": 19.0760, "lon": 72.8777},
    "41": {"city": "Pune", "area": "Pune City", "lat": 18.5204, "lon": 73.8567},
    "50": {"city": "Hyderabad", "area": "Hyderabad City", "lat": 17.3850, "lon": 78.4867},
    "56": {"city": "Bengaluru", "area": "Bengaluru Urban", "lat": 12.9716, "lon": 77.5946},
    "60": {"city": "Chennai", "area": "Chennai Central", "lat": 13.0827, "lon": 80.2707},
    "68": {"city": "Kochi", "area": "Kochi / Ernakulam", "lat": 9.9312, "lon": 76.2673},
    "70": {"city": "Kolkata", "area": "Kolkata Metro", "lat": 22.5726, "lon": 88.3639},
}

def resolve_pincode_coordinates(
    pincode: str,
    fallback_locality: Optional[str] = None,
    fallback_city: Optional[str] = None
) -> Dict[str, Any]:
    """
    Resolves any 6-digit Indian PIN code to geographic coordinates for seamless map display.
    If present in AREA_DATABASE, returns official anchor.
    Otherwise, derives geographic coordinates from regional postal prefix or nearest city.
    """
    clean = str(pincode).strip()
    if clean in AREA_DATABASE:
        return AREA_DATABASE[clean]
    
    prefix = clean[:2]
    region = CITY_PREFIXES.get(prefix)
    if region:
        return {
            "pincode": clean,
            "area": fallback_locality or region["area"],
            "city": fallback_city or region["city"],
            "latitude": region["lat"],
            "longitude": region["lon"]
        }
    
    # Generic nationwide fallback centered in India
    return {
        "pincode": clean,
        "area": fallback_locality or f"Area {clean}",
        "city": fallback_city or "India",
        "latitude": 12.9716,
        "longitude": 77.5946
    }


