import React, { useState, useEffect, useRef } from "react";
import L from "leaflet";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";
import { resolveCurrentLocation } from "../utils/locationResolver";

export const MapPage = () => {
  const { t, activePincode, setActivePincode } = useApp();

  const [days, setDays] = useState(7);
  const [radius, setRadius] = useState(10);
  const [pincodeFilter, setPincodeFilter] = useState(activePincode || "");
  const [detectedLocality, setDetectedLocality] = useState("");
  const [clusters, setClusters] = useState([]);
  const [loading, setLoading] = useState(false);
  const [viewMode, setViewMode] = useState("map"); // "map" or "list"
  const [detectingLoc, setDetectingLoc] = useState(true);

  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersLayerRef = useRef(null);
  const userMarkerRef = useRef(null);
  const userLocationDataRef = useRef(null);
  const hasAutoLocated = useRef(false);

  // Apply resolved GPS coordinates and beacon directly to Leaflet Map
  const applyLocationToMap = (loc) => {
    if (!loc || !loc.latitude || !loc.longitude) return;
    userLocationDataRef.current = loc;
    hasAutoLocated.current = true;

    if (loc.pincode) {
      setPincodeFilter(loc.pincode);
      if (typeof setActivePincode === "function") {
        setActivePincode(loc.pincode);
      }
    }
    if (loc.locality) {
      setDetectedLocality(loc.locality);
    }

    if (mapInstanceRef.current) {
      mapInstanceRef.current.flyTo([loc.latitude, loc.longitude], 14, { animate: true, duration: 1.2 });

      if (userMarkerRef.current) {
        userMarkerRef.current.remove();
      }

      const beaconIcon = L.divIcon({
        className: "user-gps-beacon",
        html: `
          <div style="position:relative; width:28px; height:28px; display:flex; align-items:center; justify-content:center;">
            <div style="position:absolute; width:28px; height:28px; background:#3b82f6; border-radius:50%; opacity:0.4; animation:spin 2s linear infinite;"></div>
            <div style="position:absolute; width:15px; height:15px; background:#2563eb; border:2.5px solid #ffffff; border-radius:50%; box-shadow:0 2px 6px rgba(0,0,0,0.4);"></div>
          </div>
        `,
        iconSize: [28, 28],
        iconAnchor: [14, 14]
      });

      const marker = L.marker([loc.latitude, loc.longitude], { icon: beaconIcon }).addTo(mapInstanceRef.current);
      marker.bindPopup(`
        <div style="font-family:sans-serif; min-width:170px; padding:2px;">
          <div style="font-size:13px; font-weight:800; color:#1e3a8a; margin-bottom:4px;">📍 You Are Here</div>
          <div style="font-size:12px; color:#475569; margin-bottom:4px;">${loc.locality}</div>
          <div style="font-size:12px; font-weight:700; color:#0f172a;">PIN: ${loc.pincode || "Detected Area"}</div>
        </div>
      `).openPopup();

      userMarkerRef.current = marker;
    }
  };

  // 100% Accurate Device Location & GPS Centering (Runs Automatically On Load)
  const detectMyLocation = async (isManual = false) => {
    setDetectingLoc(true);
    try {
      const loc = await resolveCurrentLocation();
      if (loc && loc.latitude && loc.longitude) {
        applyLocationToMap(loc);
      }
    } catch (err) {
      console.warn("Direct auto-location error:", err);
      // Fallback to backend anchor if available
      try {
        const coords = await new Promise((res, rej) =>
          navigator.geolocation.getCurrentPosition((p) => res(p.coords), rej, { enableHighAccuracy: false, timeout: 5000 })
        );
        const nearest = await api.detectArea(coords.latitude, coords.longitude);
        if (nearest && nearest.pincode) {
          applyLocationToMap({
            latitude: nearest.latitude,
            longitude: nearest.longitude,
            pincode: nearest.pincode,
            locality: `${nearest.area}, ${nearest.city}`
          });
        }
      } catch (e) {
        if (isManual) {
          alert("Location access unavailable. You can enter your 6-digit PIN code in the search box.");
        }
      }
    } finally {
      setDetectingLoc(false);
    }
  };

  // Load map data
  useEffect(() => {
    fetchMapData();
  }, [days, radius, pincodeFilter]);

  const fetchMapData = async () => {
    setLoading(true);
    try {
      const data = await api.getMap(pincodeFilter, days, radius);
      setClusters(data.clusters || []);
    } catch (err) {
      console.error("Map fetch error:", err);
    } finally {
      setLoading(false);
    }
  };

  // Initialize Leaflet Map once & Directly Auto-Detect Location on Open
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        scrollWheelZoom: true
      }).setView([12.9716, 77.5946], 11);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      }).addTo(map);

      markersLayerRef.current = L.layerGroup().addTo(map);
      mapInstanceRef.current = map;

      // Apply location if already resolved
      if (userLocationDataRef.current) {
        applyLocationToMap(userLocationDataRef.current);
      }
    }

    // DIRECT AUTO-DETECT IMMEDIATELY ON MOUNT
    detectMyLocation(false);

    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
        markersLayerRef.current = null;
      }
    };
  }, []);

  // Invalidate map size whenever viewMode switches to "map"
  useEffect(() => {
    if (viewMode === "map" && mapInstanceRef.current) {
      const timer = setTimeout(() => {
        mapInstanceRef.current.invalidateSize();
      }, 100);
      return () => clearTimeout(timer);
    }
  }, [viewMode]);

  // Update markers whenever clusters change
  useEffect(() => {
    if (!mapInstanceRef.current || !markersLayerRef.current) return;

    markersLayerRef.current.clearLayers();

    clusters.forEach((cl) => {
      const color =
        cl.severity === "CRIT"
          ? "#dc2626"
          : cl.severity === "HIGH"
          ? "#f59e0b"
          : "#0284c7";

      const markerHtml = `
        <div style="
          background: ${color};
          color: white;
          border: 2.5px solid white;
          border-radius: 50%;
          width: 38px;
          height: 38px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 800;
          font-size: 14px;
          box-shadow: 0 4px 10px rgba(0,0,0,0.3);
          cursor: pointer;
          transition: transform 0.15s ease;
        ">
          ${cl.count}
        </div>
      `;

      const icon = L.divIcon({
        html: markerHtml,
        className: "custom-map-pin",
        iconSize: [38, 38],
        iconAnchor: [19, 19],
        popupAnchor: [0, -22]
      });

      const marker = L.marker([cl.lat, cl.lng], { icon });

      // Generate scam breakdown rows for popup
      let breakdownRows = "";
      if (cl.scam_breakdown && Object.keys(cl.scam_breakdown).length > 0) {
        breakdownRows = Object.entries(cl.scam_breakdown)
          .map(([stype, cnt]) => `
            <div style="display: flex; justify-content: space-between; align-items: center; padding: 4px 8px; margin-bottom: 3px; background: #f8fafc; border-radius: 6px; font-size: 12px; border: 1px solid #f1f5f9;">
              <span style="text-transform: capitalize; color: #1e293b; font-weight: 600;">
                ${stype.replace(/-/g, " ")}
              </span>
              <span style="background: #e2e8f0; color: #0f172a; padding: 1px 7px; border-radius: 10px; font-weight: 800; font-size: 11px;">
                ${cnt}
              </span>
            </div>
          `)
          .join("");
      }

      marker.bindPopup(`
        <div style="font-family: inherit; min-width: 220px; max-width: 280px; padding: 4px;">
          <div style="font-weight: 800; font-size: 15px; color: #0f172a; margin-bottom: 2px;">
            ${cl.locality}, ${cl.city}
          </div>
          <div style="color: #64748b; font-size: 12px; margin-bottom: 10px;">
            PIN Code: ${cl.pincode}
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; font-size: 13px;">
            <span style="color: #64748b; font-weight: 500;">Total Reports:</span>
            <strong style="font-size: 15px; color: #0f172a;">${cl.count}</strong>
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; font-size: 13px;">
            <span style="color: #64748b; font-weight: 500;">Top Scam:</span>
            <strong style="text-transform: capitalize; color: #0f172a;">${cl.top_scam_type.replace(/-/g, " ")}</strong>
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; font-size: 13px;">
            <span style="color: #64748b; font-weight: 500;">Severity Level:</span>
            <span style="color: ${color}; font-weight: 800; font-size: 11px; padding: 2px 8px; border-radius: 9999px; background: ${color}15; border: 1px solid ${color}30;">
              ${cl.severity}
            </span>
          </div>

          ${breakdownRows ? `
            <div style="border-top: 1px solid #e2e8f0; padding-top: 8px; margin-top: 6px;">
              <div style="font-weight: 700; font-size: 11px; color: #64748b; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;">
                Category Breakdown:
              </div>
              <div style="max-height: 140px; overflow-y: auto;">
                ${breakdownRows}
              </div>
            </div>
          ` : ""}
        </div>
      `, { maxWidth: 300 });

      markersLayerRef.current.addLayer(marker);
    });

    // Fit map to markers only if user hasn't auto-located yet and no specific PIN is searched
    if (!hasAutoLocated.current && !pincodeFilter && clusters.length > 0 && mapInstanceRef.current && markersLayerRef.current) {
      try {
        const group = new L.featureGroup(markersLayerRef.current.getLayers());
        const bounds = group.getBounds();
        if (bounds.isValid()) {
          mapInstanceRef.current.fitBounds(bounds.pad(0.2));
        }
      } catch (e) {
        console.warn("Could not fit bounds:", e);
      }
    }
  }, [clusters]);

  return (
    <div className="container-fluid" style={{ maxWidth: "1680px" }}>
      <div className="card">
        {/* Header Toolbar */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px", marginBottom: "16px" }}>
          <div>
            <h1 className="card-title" style={{ marginBottom: "2px" }}>{t("mapTitle")}</h1>
            <p className="card-subtitle" style={{ marginBottom: 0 }}>{t("mapSubtitle")}</p>
          </div>

          <div style={{ display: "inline-flex", background: "var(--bg-subtle)", padding: "4px", borderRadius: "10px", border: "1px solid var(--border-color)" }}>
            <button
              onClick={() => setViewMode("map")}
              className={`btn ${viewMode === "map" ? "btn-primary" : "btn-outline"}`}
              style={{ height: "38px", fontSize: "14px", border: "none", borderRadius: "8px" }}
            >
              🗺️ {t("viewMap")}
            </button>
            <button
              onClick={() => setViewMode("list")}
              className={`btn ${viewMode === "list" ? "btn-primary" : "btn-outline"}`}
              style={{ height: "38px", fontSize: "14px", border: "none", borderRadius: "8px" }}
            >
              📋 {t("viewList")}
            </button>
          </div>
        </div>

        {/* Filters Bar */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "12px", background: "var(--bg-subtle)", padding: "16px", borderRadius: "var(--radius)", border: "1px solid var(--border-color)" }}>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
              <label className="form-label" style={{ fontSize: "13.5px", margin: 0 }}>Filter PIN Code (Optional)</label>
              <button
                type="button"
                onClick={() => detectMyLocation(true)}
                disabled={detectingLoc}
                style={{
                  background: "none",
                  border: "none",
                  color: "var(--brand-primary)",
                  cursor: "pointer",
                  fontSize: "12px",
                  fontWeight: 700,
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "4px",
                  padding: 0
                }}
              >
                {detectingLoc ? "Detecting..." : "📍 Re-center on Me"}
              </button>
            </div>
            <input
              type="text"
              placeholder="e.g. 560102 or leave blank"
              value={pincodeFilter}
              onChange={(e) => setPincodeFilter(e.target.value)}
              className="form-input"
              style={{ height: "40px", fontSize: "14px" }}
            />
            {detectedLocality && (
              <div style={{ marginTop: "4px", fontSize: "11.5px", color: "#166534", fontWeight: 700, display: "flex", alignItems: "center", gap: "4px" }}>
                <span>✓ Auto-located:</span>
                <span>{detectedLocality} ({pincodeFilter})</span>
              </div>
            )}
          </div>

          <div>
            <label className="form-label" style={{ fontSize: "13.5px" }}>{t("filterDays")}</label>
            <select
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              className="form-select"
              style={{ height: "40px", fontSize: "14px" }}
            >
              <option value={1}>Last 24 Hours</option>
              <option value={7}>Last 7 Days (Standard)</option>
              <option value={14}>Last 14 Days</option>
              <option value={30}>Last 30 Days</option>
            </select>
          </div>

          <div>
            <label className="form-label" style={{ fontSize: "13.5px" }}>Radius Filter</label>
            <select
              value={radius}
              onChange={(e) => setRadius(Number(e.target.value))}
              className="form-select"
              style={{ height: "40px", fontSize: "14px" }}
            >
              <option value={2}>2 km Local Area</option>
              <option value={5}>5 km City Ward</option>
              <option value={10}>10 km Metro Zone</option>
              <option value={25}>25 km Greater Region</option>
              <option value={100}>All Regions (Pan-India)</option>
            </select>
          </div>
        </div>

        {/* MAP VIEW */}
        <div style={{ display: viewMode === "map" ? "block" : "none", position: "relative" }}>
          {detectingLoc && (
            <div style={{
              position: "absolute",
              top: "14px",
              left: "50%",
              transform: "translateX(-50%)",
              zIndex: 1000,
              background: "rgba(255, 255, 255, 0.94)",
              backdropFilter: "blur(6px)",
              border: "1.5px solid #93c5fd",
              boxShadow: "0 4px 14px rgba(0,0,0,0.15)",
              padding: "7px 18px",
              borderRadius: "999px",
              fontSize: "13px",
              fontWeight: 800,
              color: "#1d4ed8",
              display: "flex",
              alignItems: "center",
              gap: "8px",
              pointerEvents: "none"
            }}>
              <span style={{ width: "12px", height: "12px", border: "2px solid #93c5fd", borderTopColor: "#1d4ed8", borderRadius: "50%", display: "inline-block", animation: "spin 1s linear infinite" }} />
              <span>Directly auto-detecting your location...</span>
            </div>
          )}
          <div ref={mapContainerRef} className="map-container" />
          <div style={{ display: "flex", gap: "20px", marginTop: "14px", fontSize: "13.5px", color: "var(--text-muted)", flexWrap: "wrap", alignItems: "center" }}>
            <span style={{ fontWeight: 600 }}>Severity Scale:</span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
              <span style={{ width: "12px", height: "12px", borderRadius: "50%", background: "#dc2626", display: "inline-block" }}></span>
              <strong>CRIT:</strong> 10+ reports or active wave
            </span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
              <span style={{ width: "12px", height: "12px", borderRadius: "50%", background: "#f59e0b", display: "inline-block" }}></span>
              <strong>HIGH:</strong> 5–9 reports
            </span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
              <span style={{ width: "12px", height: "12px", borderRadius: "50%", background: "#0284c7", display: "inline-block" }}></span>
              <strong>MED:</strong> &lt; 5 reports
            </span>
          </div>
        </div>

        {/* LIST VIEW */}
        <div style={{ display: viewMode === "list" ? "block" : "none", marginTop: "20px" }}>
          {clusters.length === 0 ? (
            <div style={{ textAlign: "center", color: "var(--text-muted)", padding: "40px 20px", background: "var(--bg-subtle)", borderRadius: "var(--radius)" }}>
              No scam clusters reported in this window.
            </div>
          ) : (
            <div style={{ display: "grid", gap: "14px" }}>
              {clusters.map((c) => (
                <div
                  key={c.pincode}
                  style={{
                    background: "var(--bg-surface)",
                    border: "1px solid var(--border-color)",
                    borderLeft: `5px solid ${
                      c.severity === "CRIT" ? "#dc2626" : c.severity === "HIGH" ? "#f59e0b" : "#0284c7"
                    }`,
                    padding: "18px 20px",
                    borderRadius: "12px",
                    boxShadow: "var(--shadow-card)"
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "12px", marginBottom: "12px" }}>
                    <div>
                      <h3 style={{ fontSize: "1.2rem", fontWeight: 800, marginBottom: "4px", color: "var(--text-main)" }}>
                        {c.locality}, {c.city} ({c.pincode})
                      </h3>
                      <div style={{ color: "var(--text-muted)", fontSize: "14px" }}>
                        Primary Threat: <strong style={{ textTransform: "capitalize", color: "var(--text-main)" }}>{c.top_scam_type.replace(/-/g, " ")}</strong>
                      </div>
                    </div>

                    <div style={{ textAlign: "right" }}>
                      <div style={{ fontSize: "1.5rem", fontWeight: 800, color: "var(--text-main)" }}>{c.count} Reports</div>
                      <span
                        style={{
                          fontSize: "12px",
                          fontWeight: 800,
                          padding: "3px 10px",
                          borderRadius: "9999px",
                          background: c.severity === "CRIT" ? "#fee2e2" : c.severity === "HIGH" ? "#fef3c7" : "#e0f2fe",
                          color: c.severity === "CRIT" ? "#991b1b" : c.severity === "HIGH" ? "#92400e" : "#0369a1",
                          display: "inline-block",
                          marginTop: "2px"
                        }}
                      >
                        {c.severity} SEVERITY
                      </span>
                    </div>
                  </div>

                  {/* Breakdown by Scam Type in List View */}
                  {c.scam_breakdown && Object.keys(c.scam_breakdown).length > 0 && (
                    <div style={{ marginTop: "12px", paddingTop: "12px", borderTop: "1px solid var(--border-color)" }}>
                      <div style={{ fontSize: "12.5px", fontWeight: 700, color: "var(--text-muted)", marginBottom: "8px" }}>
                        Breakdown by Scam Category:
                      </div>
                      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                        {Object.entries(c.scam_breakdown).map(([stype, cnt]) => (
                          <span
                            key={stype}
                            style={{
                              background: "var(--bg-subtle)",
                              border: "1px solid var(--border-color)",
                              padding: "4px 10px",
                              borderRadius: "8px",
                              fontSize: "13px",
                              fontWeight: 600,
                              display: "inline-flex",
                              alignItems: "center",
                              gap: "6px"
                            }}
                          >
                            <span style={{ textTransform: "capitalize" }}>{stype.replace(/-/g, " ")}</span>
                            <strong style={{ background: "white", padding: "1px 6px", borderRadius: "10px", fontSize: "12px", border: "1px solid var(--border-color)" }}>
                              {cnt}
                            </strong>
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
