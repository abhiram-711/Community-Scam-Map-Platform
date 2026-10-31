import React, { useState, useEffect } from "react";
import { api } from "../api/client";

export const ModeratorPage = () => {
  const [pin, setPin] = useState("");
  const [authenticated, setAuthenticated] = useState(() => sessionStorage.getItem("scammap_mod") === "true");
  
  const [stats, setStats] = useState(null);
  const [reports, setReports] = useState([]);
  const [challenges, setChallenges] = useState([]);
  const [activeTab, setActiveTab] = useState("reports"); // reports, disputes
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState(null);

  useEffect(() => {
    if (authenticated) {
      loadDashboard();
    }
  }, [authenticated]);

  const loadDashboard = async () => {
    setLoading(true);
    try {
      const [statsData, repData, chalData] = await Promise.all([
        api.getModeratorStats(),
        api.getModeratorReports(),
        api.getModeratorChallenges()
      ]);
      setStats(statsData);
      setReports(repData.reports || []);
      setChallenges(chalData || []);
    } catch (err) {
      console.error("Moderator load error:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = (e) => {
    e.preventDefault();
    if (pin === "mod2026" || pin === "admin") {
      setAuthenticated(true);
      sessionStorage.setItem("scammap_mod", "true");
    } else {
      alert("Invalid Moderator PIN. Default demo PIN: mod2026");
    }
  };

  const handleReportAction = async (reportId, action) => {
    try {
      await api.takeModeratorAction(reportId, action, `Moderator ${action} action applied`);
      setStatusMessage(`Report ${reportId} marked as ${action}ed.`);
      loadDashboard();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleChallengeReview = async (challengeId, status) => {
    const note = prompt(`Enter resolution note for dispute ${challengeId}:`, `Verified documentation approved`);
    if (!note) return;
    try {
      await api.reviewChallenge(challengeId, status, note);
      setStatusMessage(`Dispute ${challengeId} resolved as ${status}.`);
      loadDashboard();
    } catch (err) {
      alert(err.message);
    }
  };

  if (!authenticated) {
    return (
      <div className="container" style={{ maxWidth: "460px", marginTop: "40px" }}>
        <div className="card" style={{ textAlign: "center", padding: "36px 28px" }}>
          <div style={{ width: "56px", height: "56px", background: "var(--brand-light)", color: "var(--brand-hover)", borderRadius: "14px", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "28px", margin: "0 auto 16px" }}>
            🔒
          </div>
          <h1 className="card-title" style={{ fontSize: "1.45rem", marginBottom: "6px" }}>Moderator Gateway</h1>
          <p className="card-subtitle" style={{ fontSize: "14px", marginBottom: "24px" }}>Restricted to authorized trust & safety operations personnel.</p>
          <form onSubmit={handleLogin}>
            <div className="form-group" style={{ marginBottom: "16px" }}>
              <input
                type="password"
                className="form-input"
                placeholder="Enter Moderator PIN (Demo: mod2026)"
                value={pin}
                onChange={(e) => setPin(e.target.value)}
                style={{ textAlign: "center", letterSpacing: "2px", height: "46px" }}
                required
              />
            </div>
            <button type="submit" className="btn btn-primary" style={{ width: "100%", height: "46px" }}>
              Unlock Console
            </button>
            <div style={{ marginTop: "12px", fontSize: "12px", color: "var(--text-subtle)" }}>
              Demo access PIN: <code>mod2026</code>
            </div>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ maxWidth: "1560px" }}>
      <div className="card">
        {/* Header Toolbar */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px", marginBottom: "20px" }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <h1 className="card-title" style={{ marginBottom: "2px" }}>Trust & Moderation Console</h1>
              <span style={{ fontSize: "11px", fontWeight: 700, background: "#dcfce7", color: "#166534", padding: "2px 8px", borderRadius: "9999px" }}>
                Active Session
              </span>
            </div>
            <p className="card-subtitle" style={{ marginBottom: 0 }}>Review reports, evaluate trust engine scores, and adjudicate commercial dispute challenges.</p>
          </div>
          <button
            onClick={() => {
              setAuthenticated(false);
              sessionStorage.removeItem("scammap_mod");
            }}
            className="btn btn-outline"
            style={{ height: "38px", fontSize: "13.5px" }}
          >
            🔒 Lock Console
          </button>
        </div>

        {/* Stats Grid */}
        {stats && (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "12px", marginBottom: "24px" }}>
            <div style={{ background: "var(--bg-subtle)", padding: "16px", borderRadius: "12px", border: "1px solid var(--border-color)" }}>
              <div style={{ fontSize: "12.5px", color: "var(--text-muted)", fontWeight: 600 }}>Total Ingested Reports</div>
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "var(--text-main)", marginTop: "2px" }}>{stats.total_reports}</div>
            </div>
            <div style={{ background: "var(--bg-subtle)", padding: "16px", borderRadius: "12px", border: "1px solid var(--border-color)" }}>
              <div style={{ fontSize: "12.5px", color: "var(--text-muted)", fontWeight: 600 }}>Accepted by Trust Engine</div>
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#16a34a", marginTop: "2px" }}>{stats.accepted_reports}</div>
            </div>
            <div style={{ background: "var(--bg-subtle)", padding: "16px", borderRadius: "12px", border: "1px solid var(--border-color)" }}>
              <div style={{ fontSize: "12.5px", color: "var(--text-muted)", fontWeight: 600 }}>Confirmed Known Scams</div>
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#dc2626", marginTop: "2px" }}>{stats.scam_identifiers}</div>
            </div>
            <div style={{ background: "var(--bg-subtle)", padding: "16px", borderRadius: "12px", border: "1px solid var(--border-color)" }}>
              <div style={{ fontSize: "12.5px", color: "var(--text-muted)", fontWeight: 600 }}>Pending Business Disputes</div>
              <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#d97706", marginTop: "2px" }}>{stats.pending_disputes}</div>
            </div>
          </div>
        )}

        {statusMessage && (
          <div style={{ background: "#ecfdf5", border: "1px solid #a7f3d0", color: "#065f46", padding: "12px 16px", borderRadius: "10px", marginBottom: "18px", fontWeight: 600, display: "flex", alignItems: "center", gap: "8px" }}>
            <span>ℹ️</span>
            <span>{statusMessage}</span>
          </div>
        )}

        {/* Sub-Tabs */}
        <div style={{ display: "inline-flex", background: "var(--bg-subtle)", padding: "4px", borderRadius: "10px", border: "1px solid var(--border-color)", marginBottom: "20px" }}>
          <button
            onClick={() => setActiveTab("reports")}
            className={`btn ${activeTab === "reports" ? "btn-primary" : "btn-outline"}`}
            style={{ height: "38px", fontSize: "14px", border: "none", borderRadius: "8px" }}
          >
            📋 Report Review Queue ({reports.length})
          </button>
          <button
            onClick={() => setActiveTab("disputes")}
            className={`btn ${activeTab === "disputes" ? "btn-primary" : "btn-outline"}`}
            style={{ height: "38px", fontSize: "14px", border: "none", borderRadius: "8px" }}
          >
            ⚖️ Business Disputes ({challenges.length})
          </button>
        </div>

        {/* Reports Queue */}
        {activeTab === "reports" && (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "14px" }}>
              <thead>
                <tr style={{ background: "var(--bg-subtle)", textAlign: "left", borderBottom: "1px solid var(--border-color)" }}>
                  <th style={{ padding: "12px 14px", fontWeight: 700 }}>ID & Area</th>
                  <th style={{ padding: "12px 14px", fontWeight: 700 }}>Identifier (Masked)</th>
                  <th style={{ padding: "12px 14px", fontWeight: 700 }}>Category & Evidence</th>
                  <th style={{ padding: "12px 14px", fontWeight: 700 }}>Engine Score</th>
                  <th style={{ padding: "12px 14px", fontWeight: 700 }}>Signals & Notes</th>
                  <th style={{ padding: "12px 14px", fontWeight: 700 }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {reports.map((r) => (
                  <tr key={r.report_id} style={{ borderBottom: "1px solid var(--border-color)" }}>
                    <td style={{ padding: "12px 14px" }}>
                      <strong style={{ color: "var(--text-main)" }}>{r.report_id}</strong>
                      <div style={{ color: "var(--text-muted)", fontSize: "12px", marginTop: "2px" }}>{r.locality || r.pincode}</div>
                    </td>
                    <td style={{ padding: "12px 14px", fontFamily: "ui-monospace, monospace", fontWeight: 700 }}>
                      <span style={{ background: "var(--bg-subtle)", padding: "3px 8px", borderRadius: "6px", border: "1px solid var(--border-color)" }}>
                        {r.masked_value}
                      </span>
                    </td>
                    <td style={{ padding: "12px 14px" }}>
                      <div style={{ fontWeight: 600, textTransform: "capitalize" }}>{r.scam_type.replace(/-/g, " ")}</div>
                      <div style={{ color: "var(--text-muted)", fontSize: "12px" }}>{r.channel}</div>
                      <div style={{ display: "flex", gap: "4px", flexWrap: "wrap", marginTop: "4px" }}>
                        {r.has_payment_proof && <span style={{ fontSize: "11px", background: "#dcfce7", color: "#166534", padding: "1px 6px", borderRadius: "4px", fontWeight: 600 }}>💳 Payment</span>}
                        {r.has_comm_proof && <span style={{ fontSize: "11px", background: "#e0f2fe", color: "#0369a1", padding: "1px 6px", borderRadius: "4px", fontWeight: 600 }}>💬 Proof</span>}
                        {r.extracted_utr && <span style={{ fontSize: "11px", background: "#fef3c7", color: "#92400e", padding: "1px 6px", borderRadius: "4px", fontWeight: 700 }}>UTR: {r.extracted_utr}</span>}
                      </div>
                    </td>
                    <td style={{ padding: "12px 14px" }}>
                      <div>
                        <span style={{
                          display: "inline-block",
                          padding: "2px 8px",
                          borderRadius: "9999px",
                          fontSize: "11.5px",
                          fontWeight: 800,
                          background: r.trust_rank === "MOST_LIKELY_SCAM" ? "#fee2e2" : r.trust_rank === "LIKELY_SCAM" ? "#ffedd5" : r.trust_rank === "UNVERIFIED" ? "#fef9c3" : "#f1f5f9",
                          color: r.trust_rank === "MOST_LIKELY_SCAM" ? "#991b1b" : r.trust_rank === "LIKELY_SCAM" ? "#9a3412" : r.trust_rank === "UNVERIFIED" ? "#854d0e" : "#475569"
                        }}>
                          {r.trust_rank ? r.trust_rank.replace(/_/g, " ") : "UNVERIFIED"}
                        </span>
                      </div>
                      <div style={{ fontSize: "12px", color: "var(--text-muted)", marginTop: "4px" }}>
                        Score: <strong>{r.trust_score}</strong>
                      </div>
                    </td>
                    <td style={{ padding: "12px 14px", maxWidth: "260px" }}>
                      <div style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>{r.trust_reason}</div>
                      {r.sanitized_note && <div style={{ fontSize: "12px", marginTop: "4px", fontStyle: "italic", color: "var(--text-main)" }}>"{r.sanitized_note.substring(0, 50)}..."</div>}
                    </td>
                    <td style={{ padding: "12px 14px" }}>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button
                          onClick={() => handleReportAction(r.report_id, "accept")}
                          className="btn btn-outline"
                          style={{ height: "30px", padding: "0 10px", fontSize: "12px", color: "#16a34a", borderColor: "#86efac", fontWeight: 700 }}
                          title="Confirm and accept report"
                        >
                          ✓ Accept
                        </button>
                        <button
                          onClick={() => handleReportAction(r.report_id, "reject")}
                          className="btn btn-outline"
                          style={{ height: "30px", padding: "0 10px", fontSize: "12px", color: "#dc2626", borderColor: "#fca5a5", fontWeight: 700 }}
                          title="Reject report as junk or spam"
                        >
                          ✕ Reject
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Disputes Queue */}
        {activeTab === "disputes" && (
          <div style={{ display: "grid", gap: "14px" }}>
            {challenges.length === 0 ? (
              <p style={{ textAlign: "center", color: "var(--text-muted)", padding: "30px", background: "var(--bg-subtle)", borderRadius: "10px" }}>No active disputes registered.</p>
            ) : (
              challenges.map((chal) => (
                <div key={chal.challenge_id} style={{ padding: "18px 20px", border: "1px solid var(--border-color)", borderRadius: "12px", background: "var(--bg-surface)", boxShadow: "var(--shadow-sm)" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px", flexWrap: "wrap", gap: "8px" }}>
                    <h3 style={{ fontSize: "1.15rem", fontWeight: 800, color: "var(--text-main)" }}>{chal.claimant_name}</h3>
                    <span style={{ padding: "3px 10px", borderRadius: "9999px", background: "#fef3c7", color: "#92400e", fontWeight: 800, fontSize: "12px", textTransform: "uppercase" }}>
                      {chal.status}
                    </span>
                  </div>
                  <div style={{ fontSize: "14px", marginBottom: "6px" }}>
                    <strong>Disputed Identifier:</strong> <span style={{ fontFamily: "monospace" }}>{chal.identifier_value}</span> ({chal.identifier_type})
                  </div>
                  <div style={{ fontSize: "13.5px", color: "var(--text-muted)", marginBottom: "8px" }}>
                    <strong>Contact Email:</strong> {chal.contact_email}
                  </div>
                  <div style={{ background: "var(--bg-subtle)", padding: "12px", borderRadius: "8px", fontSize: "13.5px", marginBottom: "14px", border: "1px solid var(--border-color)" }}>
                    <strong>Proof Details Submitted:</strong> {chal.proof_note}
                  </div>
                  {chal.status === "under_review" && (
                    <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
                      <button
                        onClick={() => handleChallengeReview(chal.challenge_id, "approved")}
                        className="btn btn-primary"
                        style={{ height: "36px", fontSize: "13px" }}
                      >
                        ✓ Approve & Verify Business
                      </button>
                      <button
                        onClick={() => handleChallengeReview(chal.challenge_id, "rejected")}
                        className="btn btn-outline"
                        style={{ height: "36px", fontSize: "13px", color: "#dc2626", borderColor: "#fca5a5" }}
                      >
                        ✕ Reject Dispute
                      </button>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  );
};
