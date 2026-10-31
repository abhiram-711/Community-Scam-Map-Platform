import React, { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const HomePage = () => {
  const { t, activePincode } = useApp();
  const navigate = useNavigate();
  const [quickInput, setQuickInput] = useState("");
  const [quickType, setQuickType] = useState("phone");
  const [recentAlerts, setRecentAlerts] = useState([]);

  useEffect(() => {
    api.getAlerts(activePincode)
      .then((data) => setRecentAlerts(data.alerts || []))
      .catch(() => {});
  }, [activePincode]);

  const handleQuickSearch = (e) => {
    e.preventDefault();
    if (!quickInput.trim()) return;
    navigate(`/lookup?type=${quickType}&value=${encodeURIComponent(quickInput.trim())}`);
  };

  return (
    <div className="container">
      {/* Hero Section */}
      <section style={{ textAlign: "center", padding: "40px 0 24px" }}>
        <h1 style={{ fontSize: "2.8rem", fontWeight: 900, marginBottom: "16px", color: "var(--text-main)", letterSpacing: "-0.5px" }}>
          {t("appName")}
        </h1>
        <p style={{ fontSize: "1.25rem", color: "var(--text-muted)", maxWidth: "880px", margin: "0 auto 32px", lineHeight: "1.6" }}>
          {t("appTagline")}
        </p>

        {/* Universal Quick Search Box */}
        <form onSubmit={handleQuickSearch} style={{ maxWidth: "860px", margin: "0 auto 36px" }}>
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", background: "var(--bg-surface)", padding: "10px", borderRadius: "var(--radius)", border: "2px solid var(--border-color)", boxShadow: "var(--shadow)" }}>
            <select
              value={quickType}
              onChange={(e) => setQuickType(e.target.value)}
              className="form-select"
              style={{ width: "auto", minWidth: "150px", border: "none", background: "var(--bg-subtle)", fontWeight: 700, fontSize: "16px" }}
              aria-label="Select Identifier Type"
            >
              <option value="phone">📞 Phone</option>
              <option value="upi">💳 UPI ID</option>
              <option value="url">🌐 Link / URL</option>
              <option value="sender_id">💬 SMS Sender</option>
            </select>

            <input
              type="text"
              value={quickInput}
              onChange={(e) => setQuickInput(e.target.value)}
              placeholder={t("lookupPlaceholder")}
              className="form-input"
              style={{ flex: 1, border: "none", minWidth: "200px" }}
              required
            />

            <button type="submit" className="btn btn-primary" style={{ padding: "0 24px" }}>
              🔍 {t("btnCheck")}
            </button>
          </div>
        </form>
      </section>

      {/* Three Large Primary Actions */}
      <section className="action-grid">
        <Link to="/lookup" className="action-card" style={{ borderLeft: "6px solid #0284c7" }}>
          <div>
            <div className="action-card-icon" style={{ background: "#e0f2fe", color: "#0284c7" }}>
              🔍
            </div>
            <h2 className="card-title" style={{ fontSize: "1.4rem" }}>{t("actionCheckTitle")}</h2>
            <p className="card-subtitle">{t("actionCheckDesc")}</p>
          </div>
          <span className="btn btn-primary" style={{ alignSelf: "flex-start", marginTop: "16px" }}>
            {t("btnCheck")} →
          </span>
        </Link>

        <Link to="/report" className="action-card" style={{ borderLeft: "6px solid #dc2626" }}>
          <div>
            <div className="action-card-icon" style={{ background: "#fee2e2", color: "#dc2626" }}>
              ⚠️
            </div>
            <h2 className="card-title" style={{ fontSize: "1.4rem" }}>{t("actionReportTitle")}</h2>
            <p className="card-subtitle">{t("actionReportDesc")}</p>
          </div>
          <span className="btn btn-danger" style={{ alignSelf: "flex-start", marginTop: "16px" }}>
            {t("navReport")} →
          </span>
        </Link>

        <Link to="/map" className="action-card" style={{ borderLeft: "6px solid #10b981" }}>
          <div>
            <div className="action-card-icon" style={{ background: "#d1fae5", color: "#059669" }}>
              🗺️
            </div>
            <h2 className="card-title" style={{ fontSize: "1.4rem" }}>{t("actionMapTitle")}</h2>
            <p className="card-subtitle">{t("actionMapDesc")}</p>
          </div>
          <span className="btn btn-outline" style={{ alignSelf: "flex-start", marginTop: "16px" }}>
            {t("navMap")} →
          </span>
        </Link>
      </section>

      {/* Active Area Surge Alerts */}
      {recentAlerts.length > 0 && (
        <section className="card" style={{ borderLeft: "6px solid #f59e0b", background: "#fffbeb" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "8px" }}>
            <span style={{ fontSize: "24px" }}>⚡</span>
            <h3 style={{ fontSize: "1.3rem", fontWeight: 800, color: "#92400e" }}>
              Active Surge Alert in PIN {activePincode}
            </h3>
          </div>
          {recentAlerts.map((alt, idx) => (
            <div key={idx} style={{ marginTop: "6px", color: "#78350f", fontWeight: 600 }}>
              {alt.type === "SPIKE" ? (
                <span>⚠️ <strong>Unusual Surge:</strong> {alt.count} reports detected in last 24h (Baseline: {alt.baseline_per_day}/day).</span>
              ) : (
                <span>🆕 <strong>New Threat Type:</strong> First report of '{alt.scam_type}' in this area in 30 days.</span>
              )}
            </div>
          ))}
          <div style={{ marginTop: "12px" }}>
            <Link to="/alerts" style={{ color: "#b45309", fontWeight: 700, textDecoration: "underline" }}>
              View all area alerts →
            </Link>
          </div>
        </section>
      )}

      {/* Emergency Guidance Banner */}
      <section className="card" style={{ background: "#f8fafc", border: "2px dashed var(--border-color)" }}>
        <h3 style={{ fontSize: "1.25rem", fontWeight: 800, color: "var(--text-main)", marginBottom: "12px" }}>
          🚨 {t("emergencyHeader")}
        </h3>
        <ol style={{ paddingLeft: "24px", lineHeight: "1.8", fontWeight: 600, color: "var(--text-muted)" }}>
          <li>{t("emergencyStep1")}</li>
          <li>{t("emergencyStep2")}</li>
          <li>{t("emergencyStep3")}</li>
        </ol>
      </section>
    </div>
  );
};
