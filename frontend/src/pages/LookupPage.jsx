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

  const getVerdictBadge = (res) => {
    if (!res) {
      return {
        title: "✅ No Scam Reports on Record",
        badge: "No Reports",
        desc: t("noReportsFound"),
        styleClass: "NO_REPORTS"
      };
    }

    const rank = res.rank || "";
    const verdict = res.verdict || "";

    if (verdict === "VERIFIED_BUSINESS" || rank === "VERIFIED_BUSINESS") {
      return {
        title: "🛡️ Official Verified Organization",
        badge: "Verified Business",
        desc: res?.entity_name ? `Belongs to: ${res.entity_name}` : "Listed in official verified public services directory.",
        styleClass: "VERIFIED_BUSINESS"
      };
    }

    if (rank === "MOST_LIKELY_SCAM" || verdict === "KNOWN_SCAM") {
      return {
        title: "🚨 Most Likely Scam",
        badge: "Most Likely Scam",
        desc: "High-confidence scam threat corroborated by multiple independent reports and payment evidence.",
        styleClass: "KNOWN_SCAM"
      };
    }

    if (rank === "LIKELY_SCAM") {
      return {
        title: "⚠️ Likely Scam",
        badge: "Likely Scam",
        desc: "Multiple independent community reports describe consistent scam patterns.",
        styleClass: "SUSPICIOUS"
      };
    }

    if (rank === "UNVERIFIED") {
      return {
        title: "🟡 Unverified",
        badge: "Unverified",
        desc: "Reported as suspicious, but awaiting further corroborating evidence. Proceed with caution.",
        styleClass: "SUSPICIOUS"
      };
    }

    if (rank === "REJECTED") {
      return {
        title: "⚠️ Unverified / Rejected",
        badge: "Unverified",
        desc: "Reports for this identifier lacked sufficient evidence or had conflicting details.",
        styleClass: "NO_REPORTS"
      };
    }

    return {
      title: "✅ No Scam Reports on Record",
      badge: "No Reports",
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
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "10px" }}>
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
                  style={{ height: "48px", fontSize: "16px" }}
                >
                  {opt.icon} {opt.label}
                </button>
              ))}
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">{t("fieldIdentifierValue")}</label>
            <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
              <input
                type="text"
                className="form-input"
                placeholder={
                  type === "phone"
                    ? "+91 98765 43210 or 1930"
                    : type === "upi"
                    ? "username@okaxis"
                    : type === "url"
                    ? "https://sbi-kyc.in/pay"
                    : "HDFCBK"
                }
                value={value}
                onChange={(e) => setValue(e.target.value)}
                style={{ flex: 1, minWidth: "240px" }}
                required
              />
              <button type="submit" className="btn btn-primary" disabled={loading}>
                {loading ? "Checking..." : `🔍 ${t("btnCheck")}`}
              </button>
            </div>
          </div>
        </form>

        {error && (
          <div style={{ background: "#fee2e2", border: "1.5px solid #f87171", color: "#991b1b", padding: "14px 18px", borderRadius: "8px", marginTop: "16px", fontWeight: 600 }}>
            ❌ {error}
          </div>
        )}
      </div>

      {result && (
        <div className="card">
          {/* Dispute Warning if active */}
          {result.challenged && (
            <div style={{ background: "#eff6ff", border: "1.5px solid #60a5fa", color: "#1e40af", padding: "12px 16px", borderRadius: "8px", marginBottom: "16px", fontWeight: 700 }}>
              ⚖️ {t("challengedBadge")}: A legitimate enterprise has contested reports regarding this identifier.
            </div>
          )}

          {/* Verdict Box */}
          {(() => {
            const verdictInfo = getVerdictBadge(result);
            return (
              <div className={`verdict-box ${verdictInfo.styleClass}`}>
                <div className="verdict-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
                  <span>{verdictInfo.title}</span>
                  <span style={{ 
                    fontSize: "0.9rem", 
                    padding: "4px 12px", 
                    borderRadius: "16px", 
                    background: "rgba(0,0,0,0.08)", 
                    border: "1.5px solid currentColor",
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

                <p style={{ fontSize: "1.1rem", marginBottom: "12px" }}>
                  {verdictInfo.desc}
                </p>

                {result.safety_advice && (
                  <div style={{ background: "rgba(255,255,255,0.7)", padding: "12px", borderRadius: "8px", fontWeight: 700, marginTop: "8px" }}>
                    🛡️ Next step recommendation: {result.safety_advice}
                  </div>
                )}
              </div>
            );
          })()}

          {/* Report Statistics */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "16px", margin: "20px 0" }}>
            <div style={{ background: "var(--bg-subtle)", padding: "14px", borderRadius: "8px" }}>
              <div style={{ fontSize: "0.9rem", color: "var(--text-muted)", fontWeight: 600 }}>{t("recentReports")}</div>
              <div style={{ fontSize: "1.6rem", fontWeight: 800 }}>{result.report_count}</div>
            </div>

            <div style={{ background: "var(--bg-subtle)", padding: "14px", borderRadius: "8px" }}>
              <div style={{ fontSize: "0.9rem", color: "var(--text-muted)", fontWeight: 600 }}>{t("distinctReporters")}</div>
              <div style={{ fontSize: "1.6rem", fontWeight: 800 }}>{result.distinct_reporters}</div>
            </div>

            {result.scam_type && result.scam_type !== "none" && (
              <div style={{ background: "var(--bg-subtle)", padding: "14px", borderRadius: "8px" }}>
                <div style={{ fontSize: "0.9rem", color: "var(--text-muted)", fontWeight: 600 }}>Primary Category</div>
                <div style={{ fontSize: "1.2rem", fontWeight: 800, textTransform: "capitalize" }}>
                  {result.scam_type.replace(/-/g, " ")}
                </div>
              </div>
            )}
          </div>

          {/* Evidence List (Anonymous - No personal identities/IPs) */}
          {result.evidence && result.evidence.length > 0 && (
            <div style={{ marginTop: "24px" }}>
              <h3 style={{ fontSize: "1.2rem", fontWeight: 800, marginBottom: "12px" }}>
                {t("evidenceTitle")} ({result.evidence.length})
              </h3>
              <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                {result.evidence.map((ev, idx) => (
                  <div key={idx} style={{ padding: "12px 16px", background: "var(--bg-subtle)", borderRadius: "8px", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "8px", fontSize: "0.95rem" }}>
                    <span>
                      <strong>{ev.channel}</strong> • {ev.scam_type.replace(/-/g, " ")}
                    </span>
                    <span style={{ color: "var(--text-muted)" }}>
                      PIN {ev.pincode} • {new Date(ev.occurred_at).toLocaleDateString()}
                    </span>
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
