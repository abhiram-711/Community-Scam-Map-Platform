import React, { useState, useEffect, useRef } from "react";
import L from "leaflet";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const MapPage = () => {
  const { t, activePincode, setActivePincode } = useApp();

  const [days, setDays] = useState(7);
  const [radius, setRadius] = useState(10);
  const [pincodeFilter, setPincodeFilter] = useState("");
  const [clusters, setClusters] = useState([]);
  const [loading, setLoading] = useState(false);
  const [viewMode, setViewMode] = useState("map"); // "map" or "list"

  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersLayerRef = useRef(null);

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

  // Initialize Leaflet Map once
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      // Default center to Bengaluru
      const map = L.map(mapContainerRef.current, {
        scrollWheelZoom: true
      }).setView([12.9716, 77.5946], 11);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      }).addTo(map);

      markersLayerRef.current = L.layerGroup().addTo(map);
      mapInstanceRef.current = map;
    }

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
          box-shadow: 0 3px 8px rgba(0,0,0,0.35);
          cursor: pointer;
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
            <div style="display: flex; justify-content: space-between; align-items: center; padding: 4px 8px; margin-bottom: 3px; background: #f8fafc; border-radius: 4px; font-size: 12px;">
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
        <div style="font-family: system-ui, -apple-system, sans-serif; min-width: 210px; max-width: 270px; padding: 2px;">
          <div style="font-weight: 800; font-size: 15px; color: #0f172a; margin-bottom: 2px;">
            ${cl.locality}, ${cl.city}
          </div>
          <div style="color: #64748b; font-size: 12px; margin-bottom: 8px;">
            PIN: ${cl.pincode}
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; font-size: 13px;">
            <span style="color: #475569;">Total Reports:</span>
            <strong style="font-size: 15px; color: #0f172a;">${cl.count}</strong>
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; font-size: 13px;">
            <span style="color: #475569;">Top Scam:</span>
            <strong style="text-transform: capitalize; color: #0f172a;">${cl.top_scam_type.replace(/-/g, " ")}</strong>
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; font-size: 13px;">
            <span style="color: #475569;">Severity:</span>
            <span style="color: ${color}; font-weight: 800; font-size: 12px; padding: 2px 6px; border-radius: 4px; background: ${color}15;">
              ${cl.severity}
            </span>
          </div>

          ${breakdownRows ? `
            <div style="border-top: 1px solid #e2e8f0; padding-top: 8px; margin-top: 6px;">
              <div style="font-weight: 700; font-size: 11px; color: #475569; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;">
                Scams by Category:
              </div>
              <div style="max-height: 150px; overflow-y: auto;">
                ${breakdownRows}
              </div>
            </div>
          ` : ""}
        </div>
      `, { maxWidth: 290 });

      markersLayerRef.current.addLayer(marker);
    });

    // Fit map to markers if any
    if (clusters.length > 0 && mapInstanceRef.current && markersLayerRef.current) {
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
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px", marginBottom: "16px" }}>
          <div>
            <h1 className="card-title" style={{ marginBottom: "4px" }}>{t("mapTitle")}</h1>
            <p className="card-subtitle" style={{ marginBottom: 0 }}>{t("mapSubtitle")}</p>
          </div>

          <div style={{ display: "flex", gap: "8px" }}>
            <button
              onClick={() => setViewMode("map")}
              className={`btn ${viewMode === "map" ? "btn-primary" : "btn-outline"}`}
              style={{ height: "42px", fontSize: "15px" }}
            >
              🗺️ {t("viewMap")}
            </button>
            <button
              onClick={() => setViewMode("list")}
              className={`btn ${viewMode === "list" ? "btn-primary" : "btn-outline"}`}
              style={{ height: "42px", fontSize: "15px" }}
            >
              📋 {t("viewList")}
            </button>
          </div>
        </div>

        {/* Filters */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "12px", background: "var(--bg-subtle)", padding: "16px", borderRadius: "var(--radius)" }}>
          <div>
            <label className="form-label" style={{ fontSize: "0.95rem" }}>Filter PIN Code (Optional)</label>
            <input
              type="text"
              placeholder="e.g. 560102 or leave blank for all"
              value={pincodeFilter}
              onChange={(e) => setPincodeFilter(e.target.value)}
              className="form-input"
              style={{ height: "42px", fontSize: "15px" }}
            />
          </div>

          <div>
            <label className="form-label" style={{ fontSize: "0.95rem" }}>{t("filterDays")}</label>
            <select
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              className="form-select"
              style={{ height: "42px", fontSize: "15px" }}
            >
              <option value={1}>Last 24 Hours</option>
              <option value={7}>Last 7 Days (Standard)</option>
              <option value={14}>Last 14 Days</option>
              <option value={30}>Last 30 Days</option>
            </select>
          </div>

          <div>
            <label className="form-label" style={{ fontSize: "0.95rem" }}>Radius (km)</label>
            <select
              value={radius}
              onChange={(e) => setRadius(Number(e.target.value))}
              className="form-select"
              style={{ height: "42px", fontSize: "15px" }}
            >
              <option value={2}>2 km</option>
              <option value={5}>5 km</option>
              <option value={10}>10 km</option>
              <option value={25}>25 km</option>
              <option value={100}>All Regions</option>
            </select>
          </div>
        </div>

        {/* MAP VIEW (Always kept in DOM with display toggled to preserve Leaflet instance) */}
        <div style={{ display: viewMode === "map" ? "block" : "none" }}>
          <div ref={mapContainerRef} className="map-container" />
          <div style={{ display: "flex", gap: "20px", marginTop: "12px", fontSize: "0.9rem", color: "var(--text-muted)", flexWrap: "wrap" }}>
            <span>🔴 <strong>CRIT:</strong> 10+ reports or digital arrest wave</span>
            <span>🟠 <strong>HIGH:</strong> 5-9 reports</span>
            <span>🔵 <strong>MED:</strong> &lt; 5 reports</span>
          </div>
        </div>

        {/* LIST VIEW */}
        <div style={{ display: viewMode === "list" ? "block" : "none", marginTop: "20px" }}>
          {clusters.length === 0 ? (
            <p style={{ textAlign: "center", color: "var(--text-muted)", padding: "30px" }}>
              No scam clusters reported in this window.
            </p>
          ) : (
            <div style={{ display: "grid", gap: "16px" }}>
              {clusters.map((c) => (
                <div
                  key={c.pincode}
                  style={{
                    background: "var(--bg-subtle)",
                    borderLeft: `6px solid ${
                      c.severity === "CRIT" ? "#dc2626" : c.severity === "HIGH" ? "#f59e0b" : "#0284c7"
                    }`,
                    padding: "18px 20px",
                    borderRadius: "8px"
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "12px", marginBottom: "12px" }}>
                    <div>
                      <h3 style={{ fontSize: "1.25rem", fontWeight: 800, marginBottom: "4px" }}>
                        {c.locality}, {c.city} ({c.pincode})
                      </h3>
                      <div style={{ color: "var(--text-muted)", fontSize: "0.95rem" }}>
                        Top Category: <strong style={{ textTransform: "capitalize", color: "var(--text-main)" }}>{c.top_scam_type.replace(/-/g, " ")}</strong>
                      </div>
                    </div>

                    <div style={{ textAlign: "right" }}>
                      <div style={{ fontSize: "1.6rem", fontWeight: 900 }}>{c.count} Reports</div>
                      <span
                        style={{
                          fontSize: "0.85rem",
                          fontWeight: 800,
                          padding: "4px 10px",
                          borderRadius: "4px",
                          background: c.severity === "CRIT" ? "#fee2e2" : c.severity === "HIGH" ? "#fef3c7" : "#e0f2fe",
                          color: c.severity === "CRIT" ? "#991b1b" : c.severity === "HIGH" ? "#92400e" : "#0369a1"
                        }}
                      >
                        {c.severity} SEVERITY
                      </span>
                    </div>
                  </div>

                  {/* Breakdown by Scam Type in List View */}
                  {c.scam_breakdown && Object.keys(c.scam_breakdown).length > 0 && (
                    <div style={{ marginTop: "12px", paddingTop: "12px", borderTop: "1px solid rgba(0,0,0,0.08)" }}>
                      <div style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--text-muted)", marginBottom: "8px" }}>
                        Breakdown by Scam Category:
                      </div>
                      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                        {Object.entries(c.scam_breakdown).map(([stype, cnt]) => (
                          <span
                            key={stype}
                            style={{
                              background: "white",
                              border: "1px solid var(--border-color)",
                              padding: "4px 10px",
                              borderRadius: "6px",
                              fontSize: "0.85rem",
                              fontWeight: 600,
                              display: "inline-flex",
                              alignItems: "center",
                              gap: "6px"
                            }}
                          >
                            <span style={{ textTransform: "capitalize" }}>{stype.replace(/-/g, " ")}</span>
                            <strong style={{ background: "var(--bg-subtle)", padding: "1px 6px", borderRadius: "10px", fontSize: "0.8rem" }}>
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
