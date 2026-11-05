import React, { useState, useEffect } from "react";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const AlertsPage = () => {
  const { t, activePincode, setActivePincode } = useApp();

  const [pincode, setPincode] = useState(activePincode);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [detectingLoc, setDetectingLoc] = useState(false);

  useEffect(() => {
    fetchAlerts(pincode);
  }, []);

  const detectMyLocation = () => {
    if (!navigator.geolocation) {
      setError("Geolocation is not supported by your browser.");
      return;
    }
    setDetectingLoc(true);
    setError(null);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const nearest = await api.detectArea(pos.coords.latitude, pos.coords.longitude);
          if (nearest && nearest.pincode) {
            setPincode(nearest.pincode);
            fetchAlerts(nearest.pincode);
          }
        } catch (err) {
          setError("Failed to resolve nearest community area.");
        } finally {
          setDetectingLoc(false);
        }
      },
      (err) => {
        setDetectingLoc(false);
        setError("Location permission was denied or unavailable.");
      },
      { timeout: 7000, enableHighAccuracy: false }
    );
  };

  const fetchAlerts = async (targetPin) => {
    if (!targetPin || targetPin.trim().length !== 6) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.getAlerts(targetPin.trim());
      setAlerts(data.alerts || []);
      setActivePincode(targetPin.trim());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    fetchAlerts(pincode);
  };

  const setPresetPin = (pin) => {
    setPincode(pin);
    fetchAlerts(pin);
  };

  return (
    <div className="container" style={{ maxWidth: "1380px" }}>
      <div className="card">
        <h1 className="card-title">{t("alertsTitle")}</h1>
        <p className="card-subtitle">{t("alertsSubtitle")}</p>

        <form onSubmit={handleSearch} style={{ display: "flex", gap: "10px", marginBottom: "14px", flexWrap: "wrap" }}>
          <input
            type="text"
            maxLength={6}
            className="form-input"
            placeholder="Enter 6-digit PIN code (e.g. 560038)"
            value={pincode}
            onChange={(e) => setPincode(e.target.value)}
            style={{ flex: 1, minWidth: "220px", height: "46px" }}
            required
          />
          <button type="submit" className="btn btn-primary" disabled={loading} style={{ padding: "0 24px", height: "46px" }}>
            {loading ? "Checking Alerts..." : "🔍 Inspect Alerts"}
          </button>
          <button
            type="button"
            onClick={detectMyLocation}
            disabled={detectingLoc || loading}
            className="btn btn-outline"
            style={{ display: "inline-flex", alignItems: "center", gap: "6px", height: "46px", padding: "0 18px", fontWeight: 600 }}
          >
            {detectingLoc ? "Detecting..." : "📍 Near Me"}
          </button>
        </form>

        {/* Quick Area Presets */}
        <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap", fontSize: "13px", color: "var(--text-muted)", marginBottom: "24px" }}>
          <span style={{ fontWeight: 600 }}>Explore hubs:</span>
          <button
            type="button"
            onClick={() => setPresetPin("560038")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "9999px", fontSize: "12px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
          >
            Indiranagar (560038)
          </button>
          <button
            type="button"
            onClick={() => setPresetPin("560102")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "9999px", fontSize: "12px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
          >
            HSR Layout (560102)
          </button>
          <button
            type="button"
            onClick={() => setPresetPin("110001")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "9999px", fontSize: "12px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
          >
            Connaught Place (110001)
          </button>
          <button
            type="button"
            onClick={() => setPresetPin("400050")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "9999px", fontSize: "12px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
          >
            Bandra West (400050)
          </button>
        </div>

        {error && (
          <div style={{ background: "#fef2f2", border: "1px solid #fecaca", color: "#991b1b", padding: "14px 18px", borderRadius: "10px", marginBottom: "16px", fontWeight: 600, display: "flex", alignItems: "center", gap: "8px" }}>
            <span>❌</span>
            <span>{error}</span>
          </div>
        )}

        {/* Alerts List */}
        {alerts.length === 0 ? (
          <div style={{ textAlign: "center", padding: "48px 20px", background: "var(--bg-subtle)", borderRadius: "var(--radius)", border: "1px solid var(--border-color)" }}>
            <div style={{ fontSize: "40px", marginBottom: "10px" }}>🟢</div>
            <h3 style={{ fontSize: "1.25rem", fontWeight: 700, color: "var(--text-main)" }}>{t("noActiveAlerts")}</h3>
            <p style={{ color: "var(--text-muted)", marginTop: "6px", maxWidth: "600px", margin: "6px auto 0", fontSize: "14.5px" }}>
              Neither a doubling report spike nor a novel scam category has emerged in PIN {pincode} over the last 24 hours. Normal community baseline.
            </p>
          </div>
        ) : (
          <div style={{ display: "grid", gap: "16px" }}>
            {alerts.map((alt, idx) => (
              <div
                key={idx}
                style={{
                  background: alt.type === "SPIKE" ? "#fffbeb" : "#eff6ff",
                  border: `1.5px solid ${alt.type === "SPIKE" ? "#fde68a" : "#bfdbfe"}`,
                  padding: "22px",
                  borderRadius: "14px",
                  boxShadow: "var(--shadow-card)"
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "10px" }}>
                  <span style={{ fontSize: "28px" }}>{alt.type === "SPIKE" ? "⚡" : "🆕"}</span>
                  <div>
                    <h3 style={{ fontSize: "1.25rem", fontWeight: 800, color: alt.type === "SPIKE" ? "#92400e" : "#1e40af" }}>
                      {alt.type === "SPIKE" ? "Unusual Scam Spike Detected" : "New Threat Category Emerged"}
                    </h3>
                    <div style={{ fontSize: "13px", color: "var(--text-muted)", fontWeight: 600 }}>
                      PIN Code: {alt.pincode} • Window: {alt.window}
                    </div>
                  </div>
                </div>

                <div style={{ marginTop: "12px", fontSize: "15px", lineHeight: "1.6", color: "var(--text-main)" }}>
                  {alt.type === "SPIKE" ? (
                    <div>
                      <p>
                        <strong>{alt.count} verified reports</strong> were registered in the last 24 hours.
                        This is more than double the prior 7-day baseline of <strong>{alt.baseline_per_day} reports/day</strong>.
                      </p>
                      <div style={{ background: "rgba(255,255,255,0.8)", border: "1px solid rgba(0,0,0,0.06)", padding: "10px 14px", borderRadius: "8px", marginTop: "10px", fontSize: "13.5px", color: "#78350f" }}>
                        💡 <strong>Trigger Reason:</strong> High concentration of independent citizen reports detected in this locality.
                      </div>
                    </div>
                  ) : (
                    <div>
                      <p>
                        A novel scam variant (<strong style={{ textTransform: "capitalize" }}>{alt.scam_type?.replace(/-/g, " ")}</strong>) was reported in this area in the last 24 hours, with 0 prior occurrences in PIN {alt.pincode} over the last 30 days.
                      </p>
                      <div style={{ background: "rgba(255,255,255,0.8)", border: "1px solid rgba(0,0,0,0.06)", padding: "10px 14px", borderRadius: "8px", marginTop: "10px", fontSize: "13.5px", color: "#1e3a8a" }}>
                        💡 <strong>Early Threat Warning:</strong> Fraud syndicates frequently test novel scripts in localized neighborhoods before wide deployment.
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Rules Transparency Box */}
      <div className="card" style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)" }}>
        <h3 style={{ fontSize: "1.15rem", fontWeight: 800, marginBottom: "8px", color: "var(--text-main)" }}>
          🔬 How Statistical Surge Alerts Work
        </h3>
        <p style={{ fontSize: "14px", color: "var(--text-muted)", lineHeight: "1.7" }}>
          Community Scam Map suppresses noise from single isolated reports. Alerts require mathematically sound triggers:
          <br />
          1. <strong>SPIKE:</strong> Reports in 24 hours must be ≥ 2× the 7-day daily baseline AND reach at least 5 incidents.
          <br />
          2. <strong>NEW_TYPE:</strong> A category appearing in the last 24 hours that had 0 occurrences in that area in the prior 30 days.
          <br />
          3. <strong>Anti-Spoofing:</strong> Rejected reports and Sybil bursts from identical IP subnets are excluded by the trust engine.
        </p>
      </div>
    </div>
  );
};
