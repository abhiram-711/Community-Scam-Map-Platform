import pytest
from backend.app.geo_areas import find_nearest_area, AREA_DATABASE

def test_find_nearest_area_exact():
    # HSR Layout
    res = find_nearest_area(12.9116, 77.6473)
    assert res["pincode"] == "560102"
    assert res["area"] == "HSR Layout"
    assert res["city"] == "Bengaluru"
    assert res["distance_km"] == 0.0

def test_find_nearest_area_proximity():
    # Near Indiranagar (approx lat 12.98, lon 77.64)
    res = find_nearest_area(12.9790, 77.6410)
    assert res["pincode"] == "560038"
    assert res["area"] == "Indiranagar"
    assert res["distance_km"] < 1.0

def test_find_nearest_area_delhi():
    # Hauz Khas Delhi
    res = find_nearest_area(28.5494, 77.2001)
    assert res["pincode"] == "110016"
    assert res["area"] == "Hauz Khas"
    assert res["city"] == "Delhi"

def test_find_nearest_area_mumbai():
    # Bandra West Mumbai
    res = find_nearest_area(19.0596, 72.8295)
    assert res["pincode"] == "400050"
    assert res["area"] == "Bandra West"
    assert res["city"] == "Mumbai"
