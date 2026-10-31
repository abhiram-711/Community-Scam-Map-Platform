import React, { useState, useEffect } from "react";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const AlertsPage = () => {
  const { t, activePincode, setActivePincode } = useApp();

  const [pincode, setPincode] = useState(activePincode);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchAlerts(pincode);
  }, []);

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

  return (
    <div className="container" style={{ maxWidth: "1380px" }}>
      <div className="card">
        <h1 className="card-title">{t("alertsTitle")}</h1>
        <p className="card-subtitle">{t("alertsSubtitle")}</p>

        <form onSubmit={handleSearch} style={{ display: "flex", gap: "10px", marginBottom: "24px" }}>
          <input
            type="text"
            maxLength={6}
            className="form-input"
            placeholder="Enter 6-digit PIN code (e.g. 560102)"
            value={pincode}
            onChange={(e) => setPincode(e.target.value)}
            style={{ flex: 1 }}
            required
          />
          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? "Checking..." : "Inspect Alerts"}
          </button>
        </form>

        {error && (
          <div style={{ background: "#fee2e2", border: "1.5px solid #f87171", color: "#991b1b", padding: "14px", borderRadius: "8px", marginBottom: "16px" }}>
            ❌ {error}
          </div>
        )}

        {/* Alerts List */}
        {alerts.length === 0 ? (
          <div style={{ textAlign: "center", padding: "40px 20px", background: "var(--bg-subtle)", borderRadius: "var(--radius)" }}>
            <div style={{ fontSize: "42px", marginBottom: "8px" }}>🟢</div>
            <h3 style={{ fontSize: "1.25rem", fontWeight: 700 }}>{t("noActiveAlerts")}</h3>
            <p style={{ color: "var(--text-muted)", marginTop: "6px" }}>
              Neither a report doubling spike nor a new scam category has been detected in PIN {pincode} over the last 24 hours.
            </p>
          </div>
        ) : (
          <div style={{ display: "grid", gap: "16px" }}>
            {alerts.map((alt, idx) => (
              <div
                key={idx}
                style={{
                  background: alt.type === "SPIKE" ? "#fffbeb" : "#eff6ff",
                  border: `2px solid ${alt.type === "SPIKE" ? "#f59e0b" : "#3b82f6"}`,
                  padding: "20px",
                  borderRadius: "var(--radius)"
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "8px" }}>
                  <span style={{ fontSize: "28px" }}>{alt.type === "SPIKE" ? "⚡" : "🆕"}</span>
                  <div>
                    <h3 style={{ fontSize: "1.25rem", fontWeight: 800, color: alt.type === "SPIKE" ? "#92400e" : "#1e40af" }}>
                      {alt.type === "SPIKE" ? "Unusual Scam Spike Detected" : "New Threat Category Emerged"}
                    </h3>
                    <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", fontWeight: 600 }}>
                      PIN Code: {alt.pincode} • Window: {alt.window}
                    </div>
                  </div>
                </div>

                <div style={{ marginTop: "12px", fontSize: "1.05rem", lineHeight: "1.6" }}>
                  {alt.type === "SPIKE" ? (
                    <div>
                      <p>
                        <strong>{alt.count} verified reports</strong> were submitted in the last 24 hours.
                        This is more than double the prior 7-day average of <strong>{alt.baseline_per_day} reports/day</strong>.
                      </p>
                      <div style={{ background: "rgba(255,255,255,0.7)", padding: "10px", borderRadius: "6px", marginTop: "8px", fontSize: "0.95rem" }}>
                        💡 <em>Why this triggered:</em> The system detected a statistically significant concentration of independent reports in this locality.
                      </div>
                    </div>
                  ) : (
                    <div>
                      <p>
                        A novel scam variant (<strong style={{ textTransform: "capitalize" }}>{alt.scam_type?.replace(/-/g, " ")}</strong>) was reported in this area in the last 24 hours, which had not been observed in PIN {alt.pincode} over the preceding 30 days.
                      </p>
                      <div style={{ background: "rgba(255,255,255,0.7)", padding: "10px", borderRadius: "6px", marginTop: "8px", fontSize: "0.95rem" }}>
                        💡 <em>Early Warning:</em> Scam networks often test new techniques in localized neighborhoods before expanding.
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Trust & Rules Transparency Box */}
      <div className="card" style={{ background: "var(--bg-subtle)" }}>
        <h3 style={{ fontSize: "1.2rem", fontWeight: 800, marginBottom: "8px" }}>
          🔬 How Alert Rules Work
        </h3>
        <p style={{ fontSize: "0.95rem", color: "var(--text-muted)", lineHeight: "1.6" }}>
          Community Scam Map does not send noisy notifications for single isolated reports.
          Alerts require deterministic triggers:
          <br />
          1. <strong>SPIKE:</strong> Reports in 24 hours must be ≥ 2× the 7-day daily baseline AND reach at least 5 incidents.
          <br />
          2. <strong>NEW_TYPE:</strong> A category appearing in the last 24 hours that had 0 occurrences in that area in the prior 30 days.
          <br />
          3. <strong>Anti-Spoofing:</strong> Manipulated and spam reports rejected by the trust engine are completely excluded from alert calculations.
        </p>
      </div>
    </div>
  );
};
