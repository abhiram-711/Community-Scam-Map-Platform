import React, { useState, useEffect } from "react";
import { useLocation } from "react-router-dom";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const LookupPage = () => {
  const { t } = useApp();
  const location = useLocation();

  const [type, setType] = useState("phone");
  const [value, setValue] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  // Check query params if navigated with search
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const qType = params.get("type");
    const qVal = params.get("value");
    if (qType && qVal) {
      setType(qType);
      setValue(qVal);
      performLookup(qType, qVal);
    }
  }, [location.search]);

  const performLookup = async (lookupType, lookupVal) => {
    if (!lookupVal.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await api.lookup(lookupType, lookupVal.trim());
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    performLookup(type, value);
  };

  const setSampleQuery = (sampleType, sampleVal) => {
    setType(sampleType);
    setValue(sampleVal);
    performLookup(sampleType, sampleVal);
  };

  const getVerdictBadge = (res) => {
    if (!res) {
      return {
        title: "No Scam Reports on Record",
        badge: "No Reports",
        icon: "✅",
        desc: t("noReportsFound"),
        styleClass: "NO_REPORTS"
      };
    }

    const rank = res.rank || "";
    const verdict = res.verdict || "";

    if (verdict === "VERIFIED_BUSINESS" || rank === "VERIFIED_BUSINESS") {
      return {
        title: "Official Verified Organization",
        badge: "Verified Business",
        icon: "🛡️",
        desc: res?.entity_name ? `Belongs to: ${res.entity_name}` : "Listed in official verified public services directory.",
        styleClass: "VERIFIED_BUSINESS"
      };
    }

    if (rank === "MOST_LIKELY_SCAM" || verdict === "KNOWN_SCAM") {
      return {
        title: "Most Likely Scam",
        badge: "Most Likely Scam",
        icon: "🚨",
        desc: "High-confidence scam threat corroborated by multiple independent reports and payment evidence.",
        styleClass: "KNOWN_SCAM"
      };
    }

    if (rank === "LIKELY_SCAM") {
      return {
        title: "Likely Scam",
        badge: "Likely Scam",
        icon: "⚠️",
        desc: "Multiple independent community reports describe consistent scam patterns.",
        styleClass: "SUSPICIOUS"
      };
    }

    if (rank === "UNVERIFIED") {
      return {
        title: "Unverified",
        badge: "Unverified",
        icon: "🟡",
        desc: "Reported as suspicious, but awaiting further corroborating evidence. Proceed with caution.",
        styleClass: "SUSPICIOUS"
      };
    }

    if (rank === "REJECTED") {
      return {
        title: "Unverified / Rejected",
        badge: "Unverified",
        icon: "⚪",
        desc: "Reports for this identifier lacked sufficient evidence or had conflicting details.",
        styleClass: "NO_REPORTS"
      };
    }

    return {
      title: "No Scam Reports on Record",
      badge: "No Reports",
      icon: "✅",
      desc: t("noReportsFound"),
      styleClass: "NO_REPORTS"
    };
  };

  return (
    <div className="container" style={{ maxWidth: "1280px" }}>
      <div className="card">
        <h1 className="card-title">{t("lookupTitle")}</h1>
        <p className="card-subtitle">{t("lookupSubtitle")}</p>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">{t("fieldIdentifierType")}</label>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: "10px" }}>
              {[
                { id: "phone", label: t("typePhone"), icon: "📞" },
                { id: "upi", label: t("typeUpi"), icon: "💳" },
                { id: "url", label: t("typeUrl"), icon: "🌐" },
                { id: "sender_id", label: t("typeSender"), icon: "💬" }
              ].map((opt) => (
                <button
                  type="button"
                  key={opt.id}
                  onClick={() => setType(opt.id)}
                  className={`btn ${type === opt.id ? "btn-primary" : "btn-outline"}`}
                  style={{ height: "46px", fontSize: "15px" }}
                >
                  <span>{opt.icon}</span>
                  <span>{opt.label}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="form-group" style={{ marginBottom: "12px" }}>
            <label className="form-label">
              {type === "phone"
                ? (t("fieldPhoneOnly") || "Enter Phone Number Only")
                : type === "upi"
                ? (t("fieldUpiOnly") || "Enter UPI ID Only")
                : type === "url"
                ? (t("fieldUrlOnly") || "Enter Website Link Only")
                : (t("fieldSenderIdOnly") || "Enter SMS Sender ID Only")}
            </label>
            <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
              <input
                type="text"
                className="form-input"
                placeholder={
                  type === "phone"
                    ? "Enter phone number only (e.g. 9876543210 or +91 98765 43210)"
                    : type === "upi"
                    ? "Enter UPI ID only where money can be sent (e.g. scammer@okaxis or 9876543210@paytm)"
                    : type === "url"
                    ? "Enter website link (e.g. http://www.sbi-kyc.in/pay?utm=sms or sbi-kyc.in/pay)"
                    : "Enter 6-letter SMS sender ID (e.g. HDFCBK or AD-HDFCBK)"
                }
                value={value}
                onChange={(e) => {
                  let val = e.target.value;
                  if (type === "upi") val = val.replace(/\s+/g, "");
                  else if (type === "sender_id") val = val.toUpperCase().replace(/[^A-Z0-9\-]/g, "").slice(0, 10);
                  setValue(val);
                }}
                style={{ flex: 1, minWidth: "260px" }}
                required
              />
              <button
                type="submit"
                className="btn btn-primary"
                disabled={loading}
                style={{ padding: "0 28px" }}
              >
                {loading ? "Checking Database..." : `🔍 ${t("btnCheck")}`}
              </button>
            </div>
          </div>

          {/* Quick Click Samples */}
          <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap", fontSize: "13px", color: "var(--text-muted)" }}>
            <span style={{ fontWeight: 600 }}>Quick samples:</span>
            <button
              type="button"
              onClick={() => setSampleQuery("phone", "9876543210")}
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "var(--radius-full)", fontSize: "12px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
              title="Most Likely Scam: Digital Arrest"
            >
              📞 9876543210
            </button>
            <button
              type="button"
              onClick={() => setSampleQuery("upi", "refund.care@okaxis")}
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "var(--radius-full)", fontSize: "12px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
              title="Most Likely Scam: UPI Refund QR"
            >
              💳 refund.care@okaxis
            </button>
            <button
              type="button"
              onClick={() => setSampleQuery("url", "https://sbi-kyc-verify.in")}
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "var(--radius-full)", fontSize: "12px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
              title="Most Likely Scam: Fake Bank KYC Link"
            >
              🌐 sbi-kyc-verify.in
            </button>
            <button
              type="button"
              onClick={() => setSampleQuery("sender_id", "AX-ALERTS")}
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "var(--radius-full)", fontSize: "12px", fontWeight: 600, color: "var(--text-main)", cursor: "pointer" }}
              title="Most Likely Scam: Fake SMS Alert"
            >
              💬 AX-ALERTS
            </button>
            <button
              type="button"
              onClick={() => setSampleQuery("upi", "fastloan@paytm")}
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "var(--radius-full)", fontSize: "12px", fontWeight: 600, color: "var(--brand-primary)", cursor: "pointer" }}
              title="Disputed Entity: Business Challenge Under Review"
            >
              ⚖️ fastloan@paytm (Disputed)
            </button>
            <button
              type="button"
              onClick={() => setSampleQuery("phone", "1930")}
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "3px 10px", borderRadius: "var(--radius-full)", fontSize: "12px", fontWeight: 600, color: "#16a34a", cursor: "pointer" }}
              title="Verified Entity: National Cybercrime Helpline"
            >
              🛡️ 1930 (Verified)
            </button>
          </div>
        </form>

        {error && (
          <div style={{ background: "#fef2f2", border: "1px solid #fecaca", color: "#991b1b", padding: "14px 18px", borderRadius: "10px", marginTop: "18px", fontWeight: 600, display: "flex", alignItems: "center", gap: "8px" }}>
            <span>❌</span>
            <span>{error}</span>
          </div>
        )}
      </div>

      {result && (
        <div className="card">
          {/* Dispute Warning if active */}
          {result.challenged && (
            <div style={{ background: "#eff6ff", border: "1.5px solid #93c5fd", color: "#1e40af", padding: "12px 18px", borderRadius: "10px", marginBottom: "18px", fontWeight: 700, display: "flex", alignItems: "center", gap: "10px" }}>
              <span style={{ fontSize: "20px" }}>⚖️</span>
              <div>
                <strong>{t("challengedBadge")}:</strong> A legitimate merchant has contested reports regarding this identifier. Under active review.
              </div>
            </div>
          )}

          {/* Verdict Box */}
          {(() => {
            const verdictInfo = getVerdictBadge(result);
            return (
              <div className={`verdict-box ${verdictInfo.styleClass}`}>
                <div className="verdict-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
                  <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                    <span style={{ fontSize: "1.8rem" }}>{verdictInfo.icon}</span>
                    <span>{verdictInfo.title}</span>
                  </div>
                  <span style={{ 
                    fontSize: "0.85rem", 
                    padding: "4px 12px", 
                    borderRadius: "9999px", 
                    background: "rgba(0,0,0,0.06)", 
                    border: "1px solid currentColor",
                    fontWeight: 800,
                    textTransform: "uppercase",
                    letterSpacing: "0.5px"
                  }}>
                    Status: {verdictInfo.badge}
                  </span>
                </div>

                <div className="display-masked">
                  {result.display_value}
                </div>

                <p style={{ fontSize: "1.05rem", lineHeight: "1.6", marginBottom: "12px" }}>
                  {verdictInfo.desc}
                </p>

                {result.safety_advice && (
                  <div style={{ background: "rgba(255,255,255,0.8)", border: "1px solid rgba(0,0,0,0.08)", padding: "12px 16px", borderRadius: "8px", fontWeight: 600, marginTop: "10px", color: "var(--text-main)" }}>
                    🛡️ <strong>Recommended Action:</strong> {result.safety_advice}
                  </div>
                )}
              </div>
            );
          })()}

          {/* Report Statistics Grid */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "14px", margin: "20px 0" }}>
            <div style={{ background: "var(--bg-subtle)", padding: "16px", borderRadius: "10px", border: "1px solid var(--border-color)" }}>
              <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", fontWeight: 600 }}>{t("recentReports")}</div>
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "var(--text-main)", marginTop: "2px" }}>{result.report_count}</div>
            </div>

            <div style={{ background: "var(--bg-subtle)", padding: "16px", borderRadius: "10px", border: "1px solid var(--border-color)" }}>
              <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", fontWeight: 600 }}>{t("distinctReporters")}</div>
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "var(--text-main)", marginTop: "2px" }}>{result.distinct_reporters}</div>
            </div>

            {result.scam_type && result.scam_type !== "none" && (
              <div style={{ background: "var(--bg-subtle)", padding: "16px", borderRadius: "10px", border: "1px solid var(--border-color)" }}>
                <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", fontWeight: 600 }}>Primary Category</div>
                <div style={{ fontSize: "1.15rem", fontWeight: 800, color: "var(--text-main)", textTransform: "capitalize", marginTop: "4px" }}>
                  {result.scam_type.replace(/-/g, " ")}
                </div>
              </div>
            )}
          </div>

          {/* Evidence List (Anonymous - Privacy Preserved) */}
          {result.evidence && result.evidence.length > 0 && (
            <div style={{ marginTop: "24px" }}>
              <h3 style={{ fontSize: "1.15rem", fontWeight: 800, marginBottom: "12px", color: "var(--text-main)" }}>
                {t("evidenceTitle")} ({result.evidence.length})
              </h3>
              <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                {result.evidence.map((ev, idx) => (
                  <div
                    key={idx}
                    style={{
                      padding: "12px 16px",
                      background: "var(--bg-subtle)",
                      border: "1px solid var(--border-color)",
                      borderRadius: "8px",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      flexWrap: "wrap",
                      gap: "8px",
                      fontSize: "0.95rem"
                    }}
                  >
                    <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                      <span style={{ fontWeight: 700, color: "var(--brand-primary)" }}>{ev.channel}</span>
                      <span style={{ color: "var(--text-subtle)" }}>•</span>
                      <span style={{ textTransform: "capitalize", fontWeight: 600 }}>{ev.scam_type.replace(/-/g, " ")}</span>
                    </div>
                    <div style={{ color: "var(--text-muted)", fontSize: "0.85rem", fontWeight: 500 }}>
                      PIN {ev.pincode} • {new Date(ev.occurred_at).toLocaleDateString()}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
