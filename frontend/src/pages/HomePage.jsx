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

  const setSampleQuery = (type, val) => {
    setQuickType(type);
    setQuickInput(val);
    navigate(`/lookup?type=${type}&value=${encodeURIComponent(val)}`);
  };

  return (
    <div className="container">
      {/* Hero Section */}
      <section style={{ textAlign: "center", padding: "48px 0 28px", maxWidth: "960px", margin: "0 auto" }}>
        <div style={{ display: "inline-flex", alignItems: "center", gap: "8px", background: "var(--brand-light)", color: "var(--brand-hover)", padding: "6px 16px", borderRadius: "var(--radius-full)", fontSize: "13px", fontWeight: 700, marginBottom: "20px", border: "1px solid var(--brand-border)" }}>
          <span>🛡️</span>
          <span>Privacy-First • Evidence-Based • Zero Personal Data Stored</span>
        </div>

        <h1 style={{ fontSize: "2.8rem", fontWeight: 900, marginBottom: "16px", color: "var(--text-main)", letterSpacing: "-0.03em", lineHeight: "1.2" }}>
          {t("appName")}
        </h1>
        <p style={{ fontSize: "1.2rem", color: "var(--text-muted)", maxWidth: "780px", margin: "0 auto 36px", lineHeight: "1.6" }}>
          {t("appTagline")}
        </p>

        {/* Universal Clean Quick Search Box */}
        <form onSubmit={handleQuickSearch} style={{ maxWidth: "820px", margin: "0 auto 20px" }}>
          <div style={{
            display: "flex",
            alignItems: "center",
            background: "var(--bg-surface)",
            padding: "8px",
            borderRadius: "var(--radius-lg)",
            border: "2px solid var(--border-color)",
            boxShadow: "var(--shadow-card)",
            gap: "8px",
            flexWrap: "wrap"
          }}>
            <select
              value={quickType}
              onChange={(e) => setQuickType(e.target.value)}
              className="form-select"
              style={{
                width: "auto",
                minWidth: "150px",
                border: "none",
                background: "var(--bg-subtle)",
                fontWeight: 700,
                fontSize: "14.5px",
                padding: "10px 14px",
                borderRadius: "10px"
              }}
              aria-label="Select Identifier Type"
            >
              <option value="phone">📞 Phone</option>
              <option value="upi">💳 UPI ID</option>
              <option value="url">🌐 Website</option>
              <option value="sender_id">💬 SMS Sender</option>
            </select>

            <input
              type="text"
              value={quickInput}
              onChange={(e) => setQuickInput(e.target.value)}
              placeholder={t("lookupPlaceholder")}
              className="form-input"
              style={{
                flex: 1,
                border: "none",
                minWidth: "220px",
                fontSize: "16px",
                padding: "10px 14px"
              }}
              required
            />

            <button
              type="submit"
              className="btn btn-primary"
              style={{ padding: "0 28px", height: "46px" }}
            >
              🔍 {t("btnCheck")}
            </button>
          </div>
        </form>

        {/* Quick Sample Queries */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: "8px", flexWrap: "wrap", fontSize: "13px", color: "var(--text-muted)" }}>
          <span style={{ fontWeight: 600 }}>Try sample:</span>
          <button
            type="button"
            onClick={() => setSampleQuery("phone", "9876543210")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "4px 10px", borderRadius: "var(--radius-full)", fontSize: "12.5px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
            title="Most Likely Scam: Digital Arrest"
          >
            📞 9876543210
          </button>
          <button
            type="button"
            onClick={() => setSampleQuery("upi", "refund.care@okaxis")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "4px 10px", borderRadius: "var(--radius-full)", fontSize: "12.5px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
            title="Most Likely Scam: UPI Refund QR"
          >
            💳 refund.care@okaxis
          </button>
          <button
            type="button"
            onClick={() => setSampleQuery("url", "https://sbi-kyc-verify.in")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "4px 10px", borderRadius: "var(--radius-full)", fontSize: "12.5px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
            title="Most Likely Scam: Fake Bank KYC Link"
          >
            🌐 sbi-kyc-verify.in
          </button>
          <button
            type="button"
            onClick={() => setSampleQuery("sender_id", "AX-ALERTS")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "4px 10px", borderRadius: "var(--radius-full)", fontSize: "12.5px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
            title="Most Likely Scam: Fake SMS Alert"
          >
            💬 AX-ALERTS
          </button>
          <button
            type="button"
            onClick={() => setSampleQuery("upi", "fastloan@paytm")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "4px 10px", borderRadius: "var(--radius-full)", fontSize: "12.5px", fontWeight: 600, color: "var(--brand-primary)", cursor: "pointer" }}
            title="Disputed Entity: Business Challenge Under Review"
          >
            ⚖️ fastloan@paytm (Disputed)
          </button>
          <button
            type="button"
            onClick={() => setSampleQuery("phone", "1930")}
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "4px 10px", borderRadius: "var(--radius-full)", fontSize: "12.5px", fontWeight: 600, color: "#16a34a", cursor: "pointer" }}
            title="Verified Entity: National Cybercrime Helpline"
          >
            🛡️ 1930 (Verified)
          </button>
        </div>

        {/* Stat Pills */}
        <div style={{ display: "flex", justifyContent: "center", gap: "12px", marginTop: "32px", flexWrap: "wrap" }}>
          <div className="stat-pill">
            <span>⚡</span>
            <span>Sub-500ms Evidence Scoring</span>
          </div>
          <div className="stat-pill">
            <span>🔒</span>
            <span>100% Anonymous Reporting</span>
          </div>
          <div className="stat-pill">
            <span>🗺️</span>
            <span>Area-Level Geographic Defense</span>
          </div>
        </div>
      </section>

      {/* Three Large Primary Actions */}
      <section className="action-grid">
        <Link to="/lookup" className="action-card" style={{ borderTop: "4px solid #0284c7" }}>
          <div>
            <div className="action-card-icon" style={{ background: "#e0f2fe", color: "#0284c7" }}>
              🔍
            </div>
            <h2 className="card-title" style={{ fontSize: "1.35rem" }}>{t("actionCheckTitle")}</h2>
            <p className="card-subtitle">{t("actionCheckDesc")}</p>
          </div>
          <span className="btn btn-primary" style={{ alignSelf: "flex-start", marginTop: "16px" }}>
            {t("btnCheck")} →
          </span>
        </Link>

        <Link to="/report" className="action-card" style={{ borderTop: "4px solid #dc2626" }}>
          <div>
            <div className="action-card-icon" style={{ background: "#fee2e2", color: "#dc2626" }}>
              ⚠️
            </div>
            <h2 className="card-title" style={{ fontSize: "1.35rem" }}>{t("actionReportTitle")}</h2>
            <p className="card-subtitle">{t("actionReportDesc")}</p>
          </div>
          <span className="btn btn-danger" style={{ alignSelf: "flex-start", marginTop: "16px" }}>
            {t("navReport")} →
          </span>
        </Link>

        <Link to="/map" className="action-card" style={{ borderTop: "4px solid #059669" }}>
          <div>
            <div className="action-card-icon" style={{ background: "#d1fae5", color: "#059669" }}>
              🗺️
            </div>
            <h2 className="card-title" style={{ fontSize: "1.35rem" }}>{t("actionMapTitle")}</h2>
            <p className="card-subtitle">{t("actionMapDesc")}</p>
          </div>
          <span className="btn btn-outline" style={{ alignSelf: "flex-start", marginTop: "16px" }}>
            {t("navMap")} →
          </span>
        </Link>
      </section>

      {/* Active Area Surge Alerts */}
      {recentAlerts.length > 0 && (
        <section className="card" style={{ border: "1px solid #fde68a", background: "#fffbeb" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "10px" }}>
            <span style={{ fontSize: "24px" }}>⚡</span>
            <div>
              <h3 style={{ fontSize: "1.25rem", fontWeight: 800, color: "#92400e" }}>
                Active Surge Alert in PIN {activePincode}
              </h3>
              <div style={{ fontSize: "13px", color: "#b45309" }}>Live community detection triggered in your area</div>
            </div>
          </div>
          {recentAlerts.map((alt, idx) => (
            <div key={idx} style={{ marginTop: "8px", color: "#78350f", fontSize: "15px", fontWeight: 600 }}>
              {alt.type === "SPIKE" ? (
                <span>⚠️ <strong>Unusual Surge:</strong> {alt.count} reports detected in last 24h (Baseline: {alt.baseline_per_day}/day).</span>
              ) : (
                <span>🆕 <strong>New Threat Type:</strong> First report of '{alt.scam_type}' in this area in 30 days.</span>
              )}
            </div>
          ))}
          <div style={{ marginTop: "14px" }}>
            <Link to="/alerts" style={{ color: "#92400e", fontWeight: 700, textDecoration: "underline", fontSize: "14.5px" }}>
              View all area alerts →
            </Link>
          </div>
        </section>
      )}

      {/* Emergency Guidance Banner */}
      <section className="card" style={{ background: "var(--bg-surface)", border: "1.5px dashed var(--border-color)" }}>
        <h3 style={{ fontSize: "1.25rem", fontWeight: 800, color: "var(--text-main)", marginBottom: "14px", display: "flex", alignItems: "center", gap: "8px" }}>
          <span>🚨</span>
          <span>{t("emergencyHeader")}</span>
        </h3>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "16px" }}>
          <div style={{ display: "flex", gap: "12px", alignItems: "flex-start", background: "var(--bg-subtle)", padding: "14px", borderRadius: "10px" }}>
            <span style={{ background: "#dc2626", color: "white", borderRadius: "50%", width: "26px", height: "26px", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: "13px", flexShrink: 0 }}>1</span>
            <div style={{ fontSize: "14px", color: "var(--text-main)", fontWeight: 600 }}>
              {t("emergencyStep1")}
            </div>
          </div>
          <div style={{ display: "flex", gap: "12px", alignItems: "flex-start", background: "var(--bg-subtle)", padding: "14px", borderRadius: "10px" }}>
            <span style={{ background: "#dc2626", color: "white", borderRadius: "50%", width: "26px", height: "26px", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: "13px", flexShrink: 0 }}>2</span>
            <div style={{ fontSize: "14px", color: "var(--text-main)", fontWeight: 600 }}>
              {t("emergencyStep2")}
            </div>
          </div>
          <div style={{ display: "flex", gap: "12px", alignItems: "flex-start", background: "var(--bg-subtle)", padding: "14px", borderRadius: "10px" }}>
            <span style={{ background: "#dc2626", color: "white", borderRadius: "50%", width: "26px", height: "26px", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: "13px", flexShrink: 0 }}>3</span>
            <div style={{ fontSize: "14px", color: "var(--text-main)", fontWeight: 600 }}>
              {t("emergencyStep3")}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
