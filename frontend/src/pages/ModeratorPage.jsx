import React, { useState, useEffect } from "react";
import { api } from "../api/client";

const SUPER_ADMIN_EMAIL = "abhirammaheshwarapu6@gmail.com";

export const ModeratorPage = () => {
  const [adminEmail, setAdminEmail] = useState(() => sessionStorage.getItem("scammap_mod_email") || "");
  const [authenticated, setAuthenticated] = useState(() => Boolean(sessionStorage.getItem("scammap_mod_token")));
  
  // 2FA OTP Authentication States
  const [otpStep, setOtpStep] = useState(1); // 1 = Enter Email, 2 = Enter OTP
  const [otpValue, setOtpValue] = useState("");
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState(null);
  const [authSuccess, setAuthSuccess] = useState(null);
  const [devOtpNotice, setDevOtpNotice] = useState(null);
  const [timer, setTimer] = useState(300);

  const [stats, setStats] = useState(null);
  const [reports, setReports] = useState([]);
  const [challenges, setChallenges] = useState([]);
  const [accessRequests, setAccessRequests] = useState([]);
  const [activeTab, setActiveTab] = useState("reports"); // reports, disputes, access
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState(null);
  const [expandedReportId, setExpandedReportId] = useState(null);
  const [previewImage, setPreviewImage] = useState(null);

  // Pre-approve invite email state
  const [inviteEmail, setInviteEmail] = useState("");
  const [accessActionMsg, setAccessActionMsg] = useState(null);

  // Strictly check if current user is Root Super Admin
  const isSuperAdmin = adminEmail.trim().toLowerCase() === SUPER_ADMIN_EMAIL;

  // Protect Access Management: Non-super admins can NEVER access this tab
  useEffect(() => {
    if (!isSuperAdmin && activeTab === "access") {
      setActiveTab("reports");
    }
  }, [isSuperAdmin, activeTab]);

  useEffect(() => {
    const token = sessionStorage.getItem("scammap_mod_token");
    if (token) {
      api.checkAdminSession().then((res) => {
        if (res?.authenticated) {
          setAuthenticated(true);
          setAdminEmail(res.email);
          loadDashboard(res.email);
        } else {
          sessionStorage.removeItem("scammap_mod_token");
          sessionStorage.removeItem("scammap_mod_email");
          setAuthenticated(false);
        }
      }).catch(() => {
        const savedEmail = sessionStorage.getItem("scammap_mod_email") || "";
        setAuthenticated(true);
        setAdminEmail(savedEmail);
        loadDashboard(savedEmail);
      });
    }
  }, []);

  useEffect(() => {
    let interval = null;
    if (otpStep === 2 && timer > 0) {
      interval = setInterval(() => {
        setTimer((t) => t - 1);
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [otpStep, timer]);

  const loadDashboard = async (overrideEmail = null) => {
    setLoading(true);
    try {
      const currentEmail = (overrideEmail || adminEmail || sessionStorage.getItem("scammap_mod_email") || "").trim().toLowerCase();
      const userIsSuper = currentEmail === SUPER_ADMIN_EMAIL;

      const promises = [
        api.getModeratorStats(),
        api.getModeratorReports(),
        api.getModeratorChallenges()
      ];

      // Access requests are exclusively fetched if logged in as abhirammaheshwarapu6@gmail.com
      if (userIsSuper) {
        promises.push(api.getAdminAccessRequests().catch(() => ({ requests: [] })));
      }

      const results = await Promise.all(promises);
      setStats(results[0]);
      setReports(results[1].reports || []);
      setChallenges(results[2] || []);
      if (userIsSuper && results[3]) {
        setAccessRequests(results[3].requests || []);
      } else {
        setAccessRequests([]);
      }
    } catch (err) {
      console.error("Moderator load error:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleSendOtp = async (e) => {
    if (e) e.preventDefault();
    setAuthError(null);
    setAuthSuccess(null);
    setAuthLoading(true);

    const emailTrimmed = adminEmail.trim().toLowerCase();
    if (!emailTrimmed || !emailTrimmed.includes("@")) {
      setAuthError("Please enter a valid administrator email address.");
      setAuthLoading(false);
      return;
    }

    try {
      const res = await api.sendAdminOtp(emailTrimmed);
      setAuthSuccess(`✓ Verification code dispatched to ${emailTrimmed}`);
      setDevOtpNotice(res.dev_otp || null);
      setOtpStep(2);
      setTimer(res.expires_in_seconds || 300);
    } catch (err) {
      setAuthError(err.message || "Login failed. Access restricted to authorized personnel.");
    } finally {
      setAuthLoading(false);
    }
  };

  const handleVerifyOtp = async (e) => {
    if (e) e.preventDefault();
    setAuthError(null);
    setAuthSuccess(null);
    setAuthLoading(true);

    const cleanOtp = otpValue.trim();
    if (cleanOtp.length < 6) {
      setAuthError("Please enter the complete 6-digit verification code.");
      setAuthLoading(false);
      return;
    }

    try {
      const res = await api.verifyAdminOtp(adminEmail.trim().toLowerCase(), cleanOtp);
      sessionStorage.setItem("scammap_mod_token", res.token);
      sessionStorage.setItem("scammap_mod_email", res.email);
      setAdminEmail(res.email);
      setAuthenticated(true);
      setAuthSuccess("✓ Identity verified! Loading Console...");
      loadDashboard(res.email);
    } catch (err) {
      setAuthError(err.message || "Invalid or expired verification code.");
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await api.logoutAdmin();
    } catch (err) {
      console.warn("Logout error:", err);
    }
    sessionStorage.removeItem("scammap_mod_token");
    sessionStorage.removeItem("scammap_mod_email");
    setAuthenticated(false);
    setAdminEmail("");
    setActiveTab("reports");
    setOtpStep(1);
    setOtpValue("");
    setDevOtpNotice(null);
    setAuthSuccess(null);
    setAuthError(null);
  };

  const formatTimer = (secs) => {
    const m = Math.floor(secs / 60);
    const s = secs % 60;
    return `${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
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

  const handleAccessAction = async (requestId, action) => {
    try {
      const res = await api.takeAccessRequestAction(requestId, action);
      setAccessActionMsg(res.message);
      const data = await api.getAdminAccessRequests();
      setAccessRequests(data.requests || []);
      setTimeout(() => setAccessActionMsg(null), 4000);
    } catch (err) {
      alert(err.message);
    }
  };

  const handlePreApproveInvite = async (e) => {
    e.preventDefault();
    if (!inviteEmail.trim() || !inviteEmail.includes("@")) {
      alert("Please enter a valid email address to pre-approve.");
      return;
    }
    try {
      const res = await api.preApproveAdminEmail(inviteEmail.trim().toLowerCase());
      setAccessActionMsg(res.message);
      setInviteEmail("");
      const data = await api.getAdminAccessRequests();
      setAccessRequests(data.requests || []);
      setTimeout(() => setAccessActionMsg(null), 4000);
    } catch (err) {
      alert(err.message);
    }
  };

  if (!authenticated) {
    return (
      <div className="container" style={{ maxWidth: "480px", marginTop: "55px", marginBottom: "60px" }}>
        <div className="card" style={{ padding: "40px 32px", borderRadius: "18px", boxShadow: "0 10px 30px rgba(0,0,0,0.06)", border: "1px solid var(--border-color)" }}>
          {/* Header Icon & Title */}
          <div style={{ textAlign: "center", marginBottom: "26px" }}>
            <div style={{ width: "60px", height: "60px", background: "var(--brand-light)", color: "var(--brand-hover)", borderRadius: "16px", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "28px", margin: "0 auto 16px", border: "1px solid var(--brand-border)" }}>
              🔒
            </div>
            <h1 className="card-title" style={{ fontSize: "1.55rem", fontWeight: 800, marginBottom: "8px", color: "var(--text-main)" }}>
              Administrator Portal
            </h1>
            <p className="card-subtitle" style={{ fontSize: "13.5px", color: "var(--text-muted)", margin: "0 auto", lineHeight: 1.5 }}>
              Authentication required. Enter your authorized administrator email address to continue.
            </p>
          </div>

          {/* Feedback Alerts */}
          {authError && (
            <div style={{ background: "#fef2f2", border: "1px solid #fecaca", color: "#991b1b", padding: "12px 14px", borderRadius: "10px", fontSize: "13px", fontWeight: 600, marginBottom: "18px", display: "flex", alignItems: "flex-start", gap: "8px" }}>
              <span style={{ fontSize: "16px" }}>⚠️</span>
              <div>{authError}</div>
            </div>
          )}

          {authSuccess && (
            <div style={{ background: "#f0fdf4", border: "1px solid #bbf7d0", color: "#166534", padding: "12px 14px", borderRadius: "10px", fontSize: "13px", fontWeight: 600, marginBottom: "18px", display: "flex", alignItems: "flex-start", gap: "8px" }}>
              <span style={{ fontSize: "16px" }}>✓</span>
              <div>{authSuccess}</div>
            </div>
          )}

          {/* STEP 1: Enter Email */}
          {otpStep === 1 && (
            <form onSubmit={handleSendOtp}>
              <div className="form-group" style={{ marginBottom: "20px" }}>
                <label className="form-label" style={{ fontWeight: 700, fontSize: "13.5px", marginBottom: "6px", display: "block" }}>
                  Email Address
                </label>
                <input
                  type="email"
                  className="form-input"
                  placeholder="name@domain.com"
                  value={adminEmail}
                  onChange={(e) => setAdminEmail(e.target.value)}
                  style={{ height: "48px", fontSize: "14.5px" }}
                  required
                  autoFocus
                />
              </div>

              <button
                type="submit"
                disabled={authLoading}
                className="btn btn-primary"
                style={{ width: "100%", height: "48px", fontSize: "15px", fontWeight: 700, display: "flex", alignItems: "center", justifyContent: "center", gap: "8px" }}
              >
                {authLoading ? (
                  <span>Checking Authorization...</span>
                ) : (
                  <span>Continue with OTP</span>
                )}
              </button>
            </form>
          )}

          {/* STEP 2: Enter OTP */}
          {otpStep === 2 && (
            <form onSubmit={handleVerifyOtp}>
              <div style={{ background: "var(--bg-subtle)", padding: "12px 14px", borderRadius: "10px", border: "1px solid var(--border-color)", marginBottom: "18px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div>
                  <div style={{ fontSize: "11px", color: "var(--text-muted)", textTransform: "uppercase", fontWeight: 700 }}>OTP Dispatched To</div>
                  <div style={{ fontSize: "14px", fontWeight: 700, color: "var(--text-main)" }}>{adminEmail}</div>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setOtpStep(1);
                    setAuthError(null);
                    setAuthSuccess(null);
                  }}
                  style={{ background: "transparent", border: "none", color: "var(--brand-color)", fontSize: "12px", fontWeight: 700, cursor: "pointer", textDecoration: "underline" }}
                >
                  Change Email
                </button>
              </div>

              {/* Dev notice if offline / simulator available */}
              {devOtpNotice && (
                <div style={{ background: "#ecfdf5", border: "1px dashed #10b981", padding: "10px 14px", borderRadius: "8px", marginBottom: "16px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ fontSize: "12px", color: "#047857", fontWeight: 600 }}>
                    Verification Code: <strong style={{ letterSpacing: "1px" }}>{devOtpNotice}</strong>
                  </span>
                  <button
                    type="button"
                    onClick={() => setOtpValue(devOtpNotice)}
                    style={{ background: "#10b981", color: "#ffffff", border: "none", padding: "2px 8px", borderRadius: "4px", fontSize: "11px", fontWeight: 700, cursor: "pointer" }}
                  >
                    Auto-Fill
                  </button>
                </div>
              )}

              <div className="form-group" style={{ marginBottom: "18px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
                  <label className="form-label" style={{ fontWeight: 700, fontSize: "13.5px", marginBottom: 0 }}>
                    Enter 6-Digit OTP
                  </label>
                  <span style={{ fontSize: "12px", fontWeight: 700, color: timer < 60 ? "#dc2626" : "var(--brand-color)" }}>
                    ⏱️ {formatTimer(timer)}
                  </span>
                </div>
                <input
                  type="text"
                  className="form-input"
                  placeholder="• • • • • •"
                  value={otpValue}
                  onChange={(e) => setOtpValue(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  style={{ textAlign: "center", letterSpacing: "8px", fontSize: "24px", height: "54px", fontWeight: 800, fontFamily: "monospace" }}
                  required
                  autoFocus
                  maxLength={6}
                />
              </div>

              <button
                type="submit"
                disabled={authLoading || otpValue.length < 6}
                className="btn btn-primary"
                style={{ width: "100%", height: "48px", fontSize: "15px", fontWeight: 700, marginBottom: "10px" }}
              >
                {authLoading ? "Verifying..." : "Verify & Access Console"}
              </button>

              <div style={{ display: "flex", justifyContent: "center", gap: "8px", marginTop: "12px" }}>
                <button
                  type="button"
                  disabled={authLoading || timer > 270}
                  onClick={handleSendOtp}
                  style={{ background: "transparent", border: "none", color: timer > 270 ? "var(--text-muted)" : "var(--brand-color)", fontSize: "12.5px", fontWeight: 600, cursor: timer > 270 ? "not-allowed" : "pointer" }}
                >
                  ↻ Resend Code {timer > 270 ? `(${timer - 270}s)` : ""}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    );
  }

  const pendingAccessCount = accessRequests.filter((r) => r.status === "pending").length;

  return (
    <div className="container" style={{ maxWidth: "1560px" }}>
      <div className="card">
        {/* Header Toolbar with Admin Identity & Logout */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px", marginBottom: "20px", borderBottom: "1px solid var(--border-color)", paddingBottom: "16px" }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
              <h1 className="card-title" style={{ marginBottom: "2px" }}>Trust & Moderation Console</h1>
              <span style={{ fontSize: "11px", fontWeight: 800, background: "#dcfce7", color: "#166534", padding: "2px 8px", borderRadius: "9999px", display: "flex", alignItems: "center", gap: "4px" }}>
                <span>●</span> ACTIVE SESSION
              </span>
            </div>
            <p className="card-subtitle" style={{ marginBottom: 0 }}>
              {isSuperAdmin 
                ? "Review reports, evaluate trust scores, manage administrator access, and adjudicate disputes."
                : "Review community scam reports, evaluate evidence, and adjudicate disputes."
              }
            </p>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
            <div style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-color)", padding: "6px 14px", borderRadius: "8px", display: "flex", alignItems: "center", gap: "8px", fontSize: "13px" }}>
              <span>👤</span>
              <span style={{ color: "var(--text-muted)", fontWeight: 600 }}>Admin:</span>
              <strong style={{ color: "var(--text-main)" }}>{adminEmail}</strong>
              {isSuperAdmin ? (
                <span style={{ background: "#0284c7", color: "#fff", fontSize: "10px", fontWeight: 800, padding: "1px 6px", borderRadius: "4px" }}>
                  SUPER ADMIN
                </span>
              ) : (
                <span style={{ background: "#e2e8f0", color: "#475569", fontSize: "10px", fontWeight: 700, padding: "1px 6px", borderRadius: "4px" }}>
                  MODERATOR
                </span>
              )}
            </div>

            <button
              onClick={handleLogout}
              className="btn btn-outline"
              style={{ height: "38px", fontSize: "13px", color: "#dc2626", borderColor: "#fca5a5" }}
            >
              🚪 Sign Out
            </button>
          </div>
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
        <div style={{ display: "inline-flex", background: "var(--bg-subtle)", padding: "4px", borderRadius: "10px", border: "1px solid var(--border-color)", marginBottom: "20px", flexWrap: "wrap", gap: "4px" }}>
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

          {/* Access Management is strictly visible ONLY when logged in as abhirammaheshwarapu6@gmail.com */}
          {isSuperAdmin && (
            <button
              onClick={() => setActiveTab("access")}
              className={`btn ${activeTab === "access" ? "btn-primary" : "btn-outline"}`}
              style={{ height: "38px", fontSize: "14px", border: "none", borderRadius: "8px", display: "flex", alignItems: "center", gap: "6px" }}
            >
              <span>👥 Access Management</span>
              {pendingAccessCount > 0 ? (
                <span style={{ background: "#ef4444", color: "#fff", fontSize: "11px", fontWeight: 800, padding: "1px 6px", borderRadius: "9999px" }}>
                  {pendingAccessCount} Pending
                </span>
              ) : (
                <span style={{ fontSize: "12px", opacity: 0.75 }}>({accessRequests.length})</span>
              )}
            </button>
          )}
        </div>

        {/* Access Management Tab (Super Admin Section - STRICTLY restricted to abhirammaheshwarapu6@gmail.com) */}
        {activeTab === "access" && isSuperAdmin && (
          <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
            {accessActionMsg && (
              <div style={{ background: "#f0fdf4", border: "1px solid #bbf7d0", color: "#166534", padding: "12px 16px", borderRadius: "10px", fontWeight: 600 }}>
                {accessActionMsg}
              </div>
            )}

            {/* Pre-Approve Form Card */}
            <div style={{ background: "var(--bg-subtle)", padding: "20px", borderRadius: "14px", border: "1px solid var(--border-color)" }}>
              <div style={{ fontWeight: 800, fontSize: "1.05rem", color: "var(--text-main)", marginBottom: "4px" }}>
                ➕ Pre-Authorize Administrator Email
              </div>
              <p style={{ fontSize: "13px", color: "var(--text-muted)", marginBottom: "14px" }}>
                Invite a new administrator or moderator. Once authorized, they can request an OTP code and log into the console.
              </p>
              <form onSubmit={handlePreApproveInvite} style={{ display: "flex", gap: "10px", flexWrap: "wrap", maxWidth: "620px" }}>
                <input
                  type="email"
                  placeholder="Enter email to authorize (e.g. colleague@gmail.com)"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  className="form-input"
                  style={{ flex: 1, minWidth: "260px", height: "42px", fontSize: "14px" }}
                  required
                />
                <button type="submit" className="btn btn-primary" style={{ height: "42px", fontSize: "13.5px", whiteSpace: "nowrap" }}>
                  ✓ Authorize Email
                </button>
              </form>
            </div>

            {/* Captured Access Requests & Login Attempts Table */}
            <div style={{ overflowX: "auto" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
                <h3 style={{ fontSize: "1.1rem", fontWeight: 800, margin: 0, color: "var(--text-main)" }}>
                  Captured Login Attempts & Authorized Accounts ({accessRequests.length})
                </h3>
                <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                  Unauthorized login attempts are automatically captured here for your approval.
                </span>
              </div>

              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "13.5px" }}>
                <thead>
                  <tr style={{ background: "var(--bg-subtle)", textAlign: "left", borderBottom: "1px solid var(--border-color)" }}>
                    <th style={{ padding: "12px 14px", fontWeight: 700 }}>Email Address</th>
                    <th style={{ padding: "12px 14px", fontWeight: 700 }}>Role</th>
                    <th style={{ padding: "12px 14px", fontWeight: 700 }}>Attempts</th>
                    <th style={{ padding: "12px 14px", fontWeight: 700 }}>Last Attempt / Date</th>
                    <th style={{ padding: "12px 14px", fontWeight: 700 }}>Status</th>
                    <th style={{ padding: "12px 14px", fontWeight: 700, textAlign: "right" }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {accessRequests.length === 0 ? (
                    <tr>
                      <td colSpan={6} style={{ padding: "32px", textAlign: "center", color: "var(--text-muted)" }}>
                        No login attempts or access requests recorded yet.
                      </td>
                    </tr>
                  ) : (
                    accessRequests.map((req) => (
                      <tr key={req.id} style={{ borderBottom: "1px solid var(--border-color)" }}>
                        <td style={{ padding: "12px 14px", fontWeight: 700, color: "var(--text-main)" }}>
                          {req.email}
                          {req.is_super_admin && (
                            <span style={{ marginLeft: "8px", fontSize: "11px", background: "#0284c7", color: "#fff", padding: "2px 6px", borderRadius: "4px", fontWeight: 800 }}>
                              ROOT SUPER ADMIN
                            </span>
                          )}
                        </td>
                        <td style={{ padding: "12px 14px", textTransform: "capitalize", color: "var(--text-muted)" }}>
                          {req.role || "moderator"}
                        </td>
                        <td style={{ padding: "12px 14px" }}>
                          <span style={{ fontWeight: 700, color: req.attempts_count > 1 ? "#dc2626" : "var(--text-main)" }}>
                            {req.attempts_count || 1} attempt(s)
                          </span>
                        </td>
                        <td style={{ padding: "12px 14px", color: "var(--text-muted)", fontSize: "12.5px" }}>
                          {req.requested_at ? new Date(req.requested_at).toLocaleString("en-IN") : "—"}
                        </td>
                        <td style={{ padding: "12px 14px" }}>
                          {req.status === "approved" ? (
                            <span style={{ background: "#dcfce7", color: "#166534", padding: "3px 8px", borderRadius: "9999px", fontWeight: 700, fontSize: "11.5px" }}>
                              ✓ Approved
                            </span>
                          ) : req.status === "pending" ? (
                            <span style={{ background: "#fef3c7", color: "#92400e", padding: "3px 8px", borderRadius: "9999px", fontWeight: 700, fontSize: "11.5px" }}>
                              ⏳ Pending Approval
                            </span>
                          ) : (
                            <span style={{ background: "#fee2e2", color: "#991b1b", padding: "3px 8px", borderRadius: "9999px", fontWeight: 700, fontSize: "11.5px" }}>
                              ✕ Rejected
                            </span>
                          )}
                        </td>
                        <td style={{ padding: "12px 14px", textAlign: "right" }}>
                          {req.is_super_admin ? (
                            <span style={{ fontSize: "12px", color: "#166534", fontWeight: 700 }}>
                              Protected
                            </span>
                          ) : req.status === "pending" ? (
                            <div style={{ display: "flex", justifyContent: "flex-end", gap: "6px" }}>
                              <button
                                onClick={() => handleAccessAction(req.id, "approve")}
                                style={{ background: "#16a34a", color: "#ffffff", border: "none", padding: "6px 12px", borderRadius: "6px", fontSize: "12px", fontWeight: 700, cursor: "pointer" }}
                              >
                                ✓ Approve Access
                              </button>
                              <button
                                onClick={() => handleAccessAction(req.id, "reject")}
                                style={{ background: "#fee2e2", color: "#991b1b", border: "none", padding: "6px 10px", borderRadius: "6px", fontSize: "12px", fontWeight: 700, cursor: "pointer" }}
                              >
                                ✕ Reject
                              </button>
                            </div>
                          ) : req.status === "approved" ? (
                            <button
                              onClick={() => handleAccessAction(req.id, "revoke")}
                              style={{ background: "#fee2e2", color: "#dc2626", border: "none", padding: "6px 12px", borderRadius: "6px", fontSize: "12px", fontWeight: 700, cursor: "pointer" }}
                            >
                              🚫 Revoke Access
                            </button>
                          ) : (
                            <button
                              onClick={() => handleAccessAction(req.id, "approve")}
                              style={{ background: "#f0f9ff", color: "#0284c7", border: "1px solid #bae6fd", padding: "6px 12px", borderRadius: "6px", fontSize: "12px", fontWeight: 700, cursor: "pointer" }}
                            >
                              ✓ Re-Approve
                            </button>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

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
                  <th style={{ padding: "12px 14px", fontWeight: 700 }}>Actions & Inspection</th>
                </tr>
              </thead>
              <tbody>
                {reports.map((r) => {
                  const isExpanded = expandedReportId === r.report_id;
                  return (
                    <React.Fragment key={r.report_id}>
                      <tr style={{ borderBottom: isExpanded ? "none" : "1px solid var(--border-color)", background: isExpanded ? "var(--bg-subtle)" : "transparent" }}>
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
                            Credibility: <strong>{r.credibility_score ?? r.trust_score}/100</strong>
                          </div>
                        </td>
                        <td style={{ padding: "12px 14px", maxWidth: "260px" }}>
                          <div style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>{r.trust_reason}</div>
                          {r.sanitized_note && <div style={{ fontSize: "12px", marginTop: "4px", fontStyle: "italic", color: "var(--text-main)" }}>"{r.sanitized_note.substring(0, 50)}..."</div>}
                        </td>
                        <td style={{ padding: "12px 14px" }}>
                          <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", alignItems: "center" }}>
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
                          <button
                            type="button"
                            onClick={() => setExpandedReportId(isExpanded ? null : r.report_id)}
                            className="btn btn-outline"
                            style={{
                              marginTop: "8px",
                              height: "28px",
                              padding: "0 8px",
                              fontSize: "11.5px",
                              fontWeight: 700,
                              color: "var(--brand-primary)",
                              borderColor: "var(--border-color)",
                              display: "inline-flex",
                              alignItems: "center",
                              gap: "4px",
                              width: "100%",
                              justifyContent: "center"
                            }}
                          >
                            {isExpanded ? "▲ Hide Inspection" : "🔍 Inspect Bases & Images"}
                          </button>
                        </td>
                      </tr>

                      {/* Detailed Inspection Drawer */}
                      {isExpanded && (
                        <tr style={{ background: "var(--bg-subtle)", borderBottom: "2px solid var(--border-color)" }}>
                          <td colSpan={6} style={{ padding: "16px 20px" }}>
                            <div style={{ background: "var(--bg-surface)", padding: "18px 20px", borderRadius: "12px", border: "1px solid var(--border-color)", boxShadow: "var(--shadow-sm)" }}>
                              {/* 1. Score Bases Breakdown */}
                              <div style={{ marginBottom: "16px" }}>
                                <div style={{ fontWeight: 800, fontSize: "14px", color: "var(--text-main)", marginBottom: "8px", display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: "8px" }}>
                                  <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                                    <span>📊</span>
                                    <span>Credibility Score: <strong>{r.credibility_score ?? r.trust_score} / 100 pts</strong></span>
                                  </div>
                                  <div style={{ display: "flex", gap: "8px", alignItems: "center", fontSize: "12px" }}>
                                    {r.assessment && (
                                      <span style={{
                                        padding: "2px 8px",
                                        borderRadius: "6px",
                                        fontWeight: 700,
                                        background: r.assessment === "CREDIBLE" ? "#dcfce7" : r.assessment === "POTENTIAL_COORDINATED_ABUSE" ? "#fee2e2" : "#fef9c3",
                                        color: r.assessment === "CREDIBLE" ? "#166534" : r.assessment === "POTENTIAL_COORDINATED_ABUSE" ? "#991b1b" : "#854d0e"
                                      }}>
                                        {r.assessment.replace(/_/g, " ")}
                                      </span>
                                    )}
                                    {r.abuse_risk_score !== undefined && (
                                      <span style={{
                                        padding: "2px 8px",
                                        borderRadius: "6px",
                                        fontWeight: 700,
                                        background: r.abuse_risk_score >= 40 ? "#fee2e2" : "#f1f5f9",
                                        color: r.abuse_risk_score >= 40 ? "#991b1b" : "#475569"
                                      }}>
                                        Abuse Risk: {r.abuse_risk_score}%
                                      </span>
                                    )}
                                  </div>
                                </div>
                                <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                                  {r.score_breakdown && r.score_breakdown.length > 0 ? (
                                    r.score_breakdown.map((item, idx) => {
                                      const isBonus = item.startsWith("+") || item.includes("Quality:") || item.includes("Corroboration:") || item.includes("Reliability:") || item.includes("Consistency:");
                                      const isPenalty = item.startsWith("-") || item.includes("ABUSE") || item.includes("MISMATCH") || item.includes("REUSED");
                                      return (
                                        <div
                                          key={idx}
                                          style={{
                                            padding: "6px 12px",
                                            borderRadius: "6px",
                                            fontSize: "12.5px",
                                            fontWeight: 600,
                                            background: isBonus ? "#f0fdf4" : isPenalty ? "#fef2f2" : "var(--bg-subtle)",
                                            color: isBonus ? "#166534" : isPenalty ? "#991b1b" : "var(--text-main)",
                                            border: `1px solid ${isBonus ? "#bbf7d0" : isPenalty ? "#fecaca" : "var(--border-color)"}`,
                                            display: "flex",
                                            alignItems: "center",
                                            gap: "8px"
                                          }}
                                        >
                                          <span>{isBonus ? "✅" : isPenalty ? "⚠️" : "ℹ️"}</span>
                                          <span>{item}</span>
                                        </div>
                                      );
                                    })
                                  ) : (
                                    <div style={{ fontSize: "13px", color: "var(--text-muted)" }}>{r.trust_reason || "Initial registration"}</div>
                                  )}
                                </div>
                              </div>

                              {/* 2. Image Forensic Extractions Grid: UTR & Call Log */}
                              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", gap: "16px", marginTop: "16px", borderTop: "1px solid var(--border-color)", paddingTop: "16px" }}>
                                {/* Box A: Payment Proof & 12-Digit UTR Extraction */}
                                <div style={{ background: "var(--bg-subtle)", padding: "14px", borderRadius: "10px", border: "1px solid var(--border-color)" }}>
                                  <div style={{ fontWeight: 700, fontSize: "13.5px", color: "var(--text-main)", marginBottom: "8px", display: "flex", alignItems: "center", gap: "6px" }}>
                                    <span>💳</span>
                                    <span>1. Payment / UPI Receipt Proof</span>
                                  </div>

                                  <div style={{ fontSize: "13px", marginBottom: "6px" }}>
                                    <strong>Extracted 12-Digit UTR: </strong>
                                    {r.extracted_utr ? (
                                      <span style={{ fontFamily: "monospace", fontWeight: 800, fontSize: "14px", color: "#1d4ed8", background: "#dbeafe", padding: "2px 8px", borderRadius: "4px" }}>
                                        {r.extracted_utr}
                                      </span>
                                    ) : (
                                      <span style={{ color: "var(--text-muted)", fontStyle: "italic" }}>No 12-digit UTR found in receipt</span>
                                    )}
                                  </div>

                                  <div style={{ fontSize: "13px", marginBottom: "6px" }}>
                                    <strong>Entered Amount: </strong> ₹{parseFloat(r.amount_lost_inr || 0).toLocaleString("en-IN")}
                                    {r.payment_extracted_amount && (
                                      <span> | <strong>Receipt Amount: </strong> ₹{parseFloat(r.payment_extracted_amount).toLocaleString("en-IN")}</span>
                                    )}
                                  </div>

                                  {r.payment_amount_match && r.payment_amount_match !== "INCONCLUSIVE" && (
                                    <div style={{
                                      padding: "4px 8px",
                                      borderRadius: "6px",
                                      fontSize: "12px",
                                      fontWeight: 700,
                                      marginBottom: "8px",
                                      display: "inline-block",
                                      background: r.payment_amount_match === "MATCH" ? "#dcfce7" : "#fee2e2",
                                      color: r.payment_amount_match === "MATCH" ? "#166534" : "#991b1b"
                                    }}>
                                      {r.payment_amount_match === "MATCH" ? "✓ Amount Matched (+1.0 bonus applied)" : "⚠️ Amount Mismatch (-1.0 penalty applied)"}
                                    </div>
                                  )}

                                  {r.payment_screenshot ? (
                                    <div style={{ marginTop: "8px" }}>
                                      <div style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "4px" }}>Receipt Image (Click to view full size):</div>
                                      <img
                                        src={r.payment_screenshot}
                                        alt="Payment Proof"
                                        onClick={() => setPreviewImage(r.payment_screenshot)}
                                        style={{ maxHeight: "130px", maxWidth: "100%", borderRadius: "6px", border: "1px solid var(--border-color)", cursor: "pointer", objectFit: "contain", background: "#ffffff" }}
                                      />
                                    </div>
                                  ) : (
                                    <div style={{ fontSize: "12px", color: "var(--text-muted)", marginTop: "6px", fontStyle: "italic" }}>No payment screenshot attached</div>
                                  )}
                                </div>

                                {/* Box B: Call Log / Chat Proof & Phone Extraction */}
                                <div style={{ background: "var(--bg-subtle)", padding: "14px", borderRadius: "10px", border: "1px solid var(--border-color)" }}>
                                  <div style={{ fontWeight: 700, fontSize: "13.5px", color: "var(--text-main)", marginBottom: "8px", display: "flex", alignItems: "center", gap: "6px" }}>
                                    <span>💬</span>
                                    <span>2. Call Log / Chat Proof</span>
                                  </div>

                                  <div style={{ fontSize: "13px", marginBottom: "6px" }}>
                                    <strong>Extracted Phone from Call Log: </strong>
                                    {r.call_log_extracted_phone ? (
                                      <span style={{ fontFamily: "monospace", fontWeight: 800, fontSize: "14px", color: "#0369a1", background: "#e0f2fe", padding: "2px 8px", borderRadius: "4px" }}>
                                        {r.call_log_extracted_phone}
                                      </span>
                                    ) : (
                                      <span style={{ color: "var(--text-muted)", fontStyle: "italic" }}>No phone number found in call log image</span>
                                    )}
                                  </div>

                                  <div style={{ fontSize: "13px", marginBottom: "6px" }}>
                                    <strong>Reported Target Identifier: </strong>
                                    <span style={{ fontFamily: "monospace", fontWeight: 700 }}>{r.identifier_value || r.masked_value}</span>
                                  </div>

                                  {r.call_log_match && r.call_log_match !== "INCONCLUSIVE" && (
                                    <div style={{
                                      padding: "4px 8px",
                                      borderRadius: "6px",
                                      fontSize: "12px",
                                      fontWeight: 700,
                                      marginBottom: "8px",
                                      display: "inline-block",
                                      background: r.call_log_match === "MATCH" ? "#dcfce7" : "#fee2e2",
                                      color: r.call_log_match === "MATCH" ? "#166534" : "#991b1b"
                                    }}>
                                      {r.call_log_match === "MATCH" ? "✓ Phone Matched Reported Target (+1.0 bonus applied)" : "⚠️ Phone Mismatch with Reported Target (-1.0 penalty applied)"}
                                    </div>
                                  )}

                                  {r.communication_screenshot ? (
                                    <div style={{ marginTop: "8px" }}>
                                      <div style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "4px" }}>Call Log Image (Click to view full size):</div>
                                      <img
                                        src={r.communication_screenshot}
                                        alt="Call Log Proof"
                                        onClick={() => setPreviewImage(r.communication_screenshot)}
                                        style={{ maxHeight: "130px", maxWidth: "100%", borderRadius: "6px", border: "1px solid var(--border-color)", cursor: "pointer", objectFit: "contain", background: "#ffffff" }}
                                      />
                                    </div>
                                  ) : (
                                    <div style={{ fontSize: "12px", color: "var(--text-muted)", marginTop: "6px", fontStyle: "italic" }}>No call log screenshot attached</div>
                                  )}
                                </div>
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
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
        {/* Image Preview Modal */}
        {previewImage && (
          <div
            onClick={() => setPreviewImage(null)}
            style={{
              position: "fixed",
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              background: "rgba(0, 0, 0, 0.75)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              zIndex: 9999,
              padding: "20px"
            }}
          >
            <div
              onClick={(e) => e.stopPropagation()}
              style={{
                background: "#ffffff",
                padding: "16px",
                borderRadius: "14px",
                maxWidth: "92vw",
                maxHeight: "90vh",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                boxShadow: "0 20px 25px -5px rgba(0, 0, 0, 0.3)"
              }}
            >
              <img
                src={previewImage}
                alt="Evidence Full Preview"
                style={{ maxWidth: "100%", maxHeight: "78vh", objectFit: "contain", borderRadius: "8px" }}
              />
              <button
                type="button"
                onClick={() => setPreviewImage(null)}
                className="btn btn-primary"
                style={{ marginTop: "14px", height: "36px", padding: "0 24px" }}
              >
                ✕ Close Image
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
