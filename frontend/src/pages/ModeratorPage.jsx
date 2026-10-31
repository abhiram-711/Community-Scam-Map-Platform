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
      <div className="container" style={{ maxWidth: "450px", marginTop: "40px" }}>
        <div className="card" style={{ textAlign: "center" }}>
          <div style={{ fontSize: "40px", marginBottom: "10px" }}>🔒</div>
          <h1 className="card-title" style={{ fontSize: "1.4rem" }}>Moderator Gateway</h1>
          <p className="card-subtitle">Restricted to authorized trust & safety personnel.</p>
          <form onSubmit={handleLogin}>
            <div className="form-group">
              <input
                type="password"
                className="form-input"
                placeholder="Enter Moderator PIN (Demo: mod2026)"
                value={pin}
                onChange={(e) => setPin(e.target.value)}
                required
              />
            </div>
            <button type="submit" className="btn btn-primary" style={{ width: "100%" }}>
              Unlock Console
            </button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="container">
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "16px" }}>
          <div>
            <h1 className="card-title" style={{ marginBottom: "4px" }}>Moderation & Trust Console</h1>
            <p className="card-subtitle" style={{ marginBottom: 0 }}>Review reports, examine coordination patterns, and resolve business disputes.</p>
          </div>
          <button
            onClick={() => {
              setAuthenticated(false);
              sessionStorage.removeItem("scammap_mod");
            }}
            className="btn btn-outline"
            style={{ height: "40px", fontSize: "14px" }}
          >
            Lock Console
          </button>
        </div>

        {/* Stats Grid */}
        {stats && (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))", gap: "12px", marginBottom: "20px" }}>
            <div style={{ background: "var(--bg-subtle)", padding: "14px", borderRadius: "8px" }}>
              <div style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>Total Ingestion</div>
              <div style={{ fontSize: "1.5rem", fontWeight: 800 }}>{stats.total_reports}</div>
            </div>
            <div style={{ background: "var(--bg-subtle)", padding: "14px", borderRadius: "8px" }}>
              <div style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>Accepted by Trust Engine</div>
              <div style={{ fontSize: "1.5rem", fontWeight: 800, color: "#16a34a" }}>{stats.accepted_reports}</div>
            </div>
            <div style={{ background: "var(--bg-subtle)", padding: "14px", borderRadius: "8px" }}>
              <div style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>Known Scams Confirmed</div>
              <div style={{ fontSize: "1.5rem", fontWeight: 800, color: "#dc2626" }}>{stats.scam_identifiers}</div>
            </div>
            <div style={{ background: "var(--bg-subtle)", padding: "14px", borderRadius: "8px" }}>
              <div style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>Pending Business Disputes</div>
              <div style={{ fontSize: "1.5rem", fontWeight: 800, color: "#f59e0b" }}>{stats.pending_disputes}</div>
            </div>
          </div>
        )}

        {statusMessage && (
          <div style={{ background: "#ecfdf5", border: "1px solid #10b981", color: "#065f46", padding: "10px 14px", borderRadius: "6px", marginBottom: "16px", fontWeight: 600 }}>
            ℹ️ {statusMessage}
          </div>
        )}

        {/* Sub-Tabs */}
        <div style={{ display: "flex", gap: "8px", borderBottom: "2px solid var(--border-color)", paddingBottom: "10px", marginBottom: "16px" }}>
          <button
            onClick={() => setActiveTab("reports")}
            className={`btn ${activeTab === "reports" ? "btn-primary" : "btn-outline"}`}
            style={{ height: "40px", fontSize: "15px" }}
          >
            Review Queue ({reports.length})
          </button>
          <button
            onClick={() => setActiveTab("disputes")}
            className={`btn ${activeTab === "disputes" ? "btn-primary" : "btn-outline"}`}
            style={{ height: "40px", fontSize: "15px" }}
          >
            Business Disputes ({challenges.length})
          </button>
        </div>

        {/* Reports Queue */}
        {activeTab === "reports" && (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.95rem" }}>
              <thead>
                <tr style={{ background: "var(--bg-subtle)", textAlign: "left" }}>
                  <th style={{ padding: "10px" }}>ID & Area</th>
                  <th style={{ padding: "10px" }}>Identifier (Masked)</th>
                  <th style={{ padding: "10px" }}>Category / Channel</th>
                  <th style={{ padding: "10px" }}>Trust Score</th>
                  <th style={{ padding: "10px" }}>Notes / Flags</th>
                  <th style={{ padding: "10px" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {reports.map((r) => (
                  <tr key={r.report_id} style={{ borderBottom: "1px solid var(--border-color)" }}>
                    <td style={{ padding: "10px" }}>
                      <strong>{r.report_id}</strong>
                      <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>{r.locality || r.pincode}</div>
                    </td>
                    <td style={{ padding: "10px", fontFamily: "monospace", fontWeight: 700 }}>
                      {r.masked_value}
                    </td>
                    <td style={{ padding: "10px" }}>
                      <div>{r.scam_type.replace(/-/g, " ")}</div>
                      <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>{r.channel}</div>
                      <div style={{ display: "flex", gap: "4px", flexWrap: "wrap", marginTop: "4px" }}>
                        {r.has_payment_proof && <span style={{ fontSize: "11px", background: "#dcfce7", color: "#166534", padding: "2px 6px", borderRadius: "4px" }}>💳 Payment</span>}
                        {r.has_comm_proof && <span style={{ fontSize: "11px", background: "#e0f2fe", color: "#0369a1", padding: "2px 6px", borderRadius: "4px" }}>💬 Proof</span>}
                        {r.extracted_utr && <span style={{ fontSize: "11px", background: "#fef3c7", color: "#92400e", padding: "2px 6px", borderRadius: "4px" }}>UTR: {r.extracted_utr}</span>}
                      </div>
                    </td>
                    <td style={{ padding: "10px" }}>
                      <div>
                        <span style={{
                          display: "inline-block",
                          padding: "2px 8px",
                          borderRadius: "12px",
                          fontSize: "12px",
                          fontWeight: 800,
                          background: r.trust_rank === "MOST_LIKELY_SCAM" ? "#fee2e2" : r.trust_rank === "LIKELY_SCAM" ? "#ffedd5" : r.trust_rank === "UNVERIFIED" ? "#fef9c3" : "#f1f5f9",
                          color: r.trust_rank === "MOST_LIKELY_SCAM" ? "#991b1b" : r.trust_rank === "LIKELY_SCAM" ? "#9a3412" : r.trust_rank === "UNVERIFIED" ? "#854d0e" : "#475569"
                        }}>
                          {r.trust_rank ? r.trust_rank.replace(/_/g, " ") : "UNVERIFIED"}
                        </span>
                      </div>
                      <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "4px" }}>
                        Score: <strong>{r.trust_score}</strong>
                      </div>
                    </td>
                    <td style={{ padding: "10px", maxWidth: "220px" }}>
                      <div style={{ fontSize: "0.85rem", color: "#64748b" }}>{r.trust_reason}</div>
                      {r.sanitized_note && <div style={{ fontSize: "0.85rem", marginTop: "4px" }}>"{r.sanitized_note.substring(0, 50)}..."</div>}
                    </td>
                    <td style={{ padding: "10px" }}>
                      <div style={{ display: "flex", gap: "4px" }}>
                        <button
                          onClick={() => handleReportAction(r.report_id, "accept")}
                          className="btn btn-outline"
                          style={{ height: "32px", padding: "0 8px", fontSize: "12px", color: "#16a34a", borderColor: "#16a34a" }}
                          title="Confirm report"
                        >
                          ✓
                        </button>
                        <button
                          onClick={() => handleReportAction(r.report_id, "reject")}
                          className="btn btn-outline"
                          style={{ height: "32px", padding: "0 8px", fontSize: "12px", color: "#dc2626", borderColor: "#dc2626" }}
                          title="Reject report"
                        >
                          ✕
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
              <p style={{ textAlign: "center", color: "var(--text-muted)", padding: "20px" }}>No active disputes registered.</p>
            ) : (
              challenges.map((chal) => (
                <div key={chal.challenge_id} style={{ padding: "16px", border: "1px solid var(--border-color)", borderRadius: "8px", background: "var(--bg-subtle)" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                    <h3 style={{ fontSize: "1.15rem", fontWeight: 800 }}>{chal.claimant_name}</h3>
                    <span style={{ padding: "4px 10px", borderRadius: "12px", background: "#fef3c7", color: "#92400e", fontWeight: 700, fontSize: "0.85rem", textTransform: "uppercase" }}>
                      {chal.status}
                    </span>
                  </div>
                  <div style={{ fontSize: "0.95rem", marginBottom: "6px" }}>
                    <strong>Disputed Identifier:</strong> {chal.identifier_value} ({chal.identifier_type})
                  </div>
                  <div style={{ fontSize: "0.9rem", color: "var(--text-muted)", marginBottom: "8px" }}>
                    <strong>Contact:</strong> {chal.contact_email}
                  </div>
                  <div style={{ background: "white", padding: "10px", borderRadius: "6px", fontSize: "0.9rem", marginBottom: "12px" }}>
                    <strong>Proof Details:</strong> {chal.proof_note}
                  </div>
                  {chal.status === "under_review" && (
                    <div style={{ display: "flex", gap: "10px" }}>
                      <button
                        onClick={() => handleChallengeReview(chal.challenge_id, "approved")}
                        className="btn btn-primary"
                        style={{ height: "36px", fontSize: "13px" }}
                      >
                        Approve & Verify Business
                      </button>
                      <button
                        onClick={() => handleChallengeReview(chal.challenge_id, "rejected")}
                        className="btn btn-outline"
                        style={{ height: "36px", fontSize: "13px", color: "#dc2626", borderColor: "#dc2626" }}
                      >
                        Reject Dispute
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
