import React, { useState, useEffect } from "react";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const LicensePage = () => {
  const { t, checkLicense } = useApp();

  const [licenseStatus, setLicenseStatus] = useState(null);
  const [jsonInput, setJsonInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState(null);

  useEffect(() => {
    fetchLicense();
  }, []);

  const fetchLicense = async () => {
    try {
      const data = await api.getLicense();
      setLicenseStatus(data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleUpload = async (e) => {
    if (e) e.preventDefault();
    if (!jsonInput.trim()) return;

    setLoading(true);
    setMsg(null);
    try {
      const parsed = JSON.parse(jsonInput.trim());
      const res = await api.uploadLicense(parsed);
      setLicenseStatus(res);
      await checkLicense();
      setMsg({ type: "success", text: `License installed successfully! Status: ${res.status}` });
    } catch (err) {
      setMsg({ type: "error", text: err.message });
    } finally {
      setLoading(false);
    }
  };

  // Cryptographically signed presets matching the system's Ed25519 verify key
  const PRESET_VALID_LICENSE = {
    licensee: "Community Scam Map Demo",
    expires_at: "2027-12-31T23:59:59+05:30",
    signature: "b4070ea48380393e1e3646b3eea45df722ed3d7b736e407a8a6c8385ce6f6214812e5519e27d2db39e3383902ef06a47802d26cc06e35570a0b87f989b36c70b"
  };

  const PRESET_EXPIRED_LICENSE = {
    licensee: "Evaluation Expired License",
    expires_at: "2024-01-01T00:00:00Z",
    signature: "1645dacb85030eeb0ee974a52f50f893d6761b615ab422722fe6ca1af066b11e29d1c08fa243ca435321c47d8bb8184d3ab97e655e25de954509ec036f26670d"
  };

  // Presets for the 4-step live judge demonstration
  const loadPreset = (presetType) => {
    if (presetType === "expired") {
      setJsonInput(JSON.stringify(PRESET_EXPIRED_LICENSE, null, 2));
    } else if (presetType === "renewed") {
      setJsonInput(JSON.stringify(PRESET_VALID_LICENSE, null, 2));
    }
  };

  const executeDemoStep = async (action) => {
    setLoading(true);
    setMsg(null);
    try {
      if (action === "expire_now") {
        const res = await api.uploadLicense(PRESET_EXPIRED_LICENSE);
        setLicenseStatus(res);
        await checkLicense();
        setMsg({
          type: "success",
          text: "Step 2 & 3: Expired license installed! Status is LICENSE_EXPIRED. Protected endpoints now return HTTP 403, and the emergency banner is visible."
        });
      } else if (action === "renew_now") {
        const res = await api.uploadLicense(PRESET_VALID_LICENSE);
        setLicenseStatus(res);
        await checkLicense();
        setMsg({
          type: "success",
          text: "Step 4: 1-Year renewed license installed! System restored immediately with zero downtime."
        });
      }
    } catch (err) {
      setMsg({ type: "error", text: err.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ maxWidth: "1280px" }}>
      <div className="card">
        <h1 className="card-title">Signed Cryptographic Licensing System</h1>
        <p className="card-subtitle">
          Ed25519 digital signature enforcement. Prevents tampering, manages expirations, and supports zero-downtime hot renewal.
        </p>

        {/* Current Status Box */}
        {licenseStatus && (
          <div
            style={{
              padding: "20px",
              borderRadius: "var(--radius)",
              border: "2px solid",
              background: licenseStatus.valid ? "#ecfdf5" : "#fef2f2",
              borderColor: licenseStatus.valid ? "#10b981" : "#ef4444",
              marginBottom: "24px"
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
              <div style={{ fontSize: "1.3rem", fontWeight: 800 }}>
                {licenseStatus.valid ? "🛡️ License Active & Valid" : "⚠️ License Expired / Inactive"}
              </div>
              <span
                style={{
                  padding: "4px 12px",
                  borderRadius: "12px",
                  fontWeight: 800,
                  fontSize: "0.85rem",
                  background: licenseStatus.valid ? "#d1fae5" : "#fee2e2",
                  color: licenseStatus.valid ? "#065f46" : "#991b1b"
                }}
              >
                {licenseStatus.status}
              </span>
            </div>

            <div style={{ fontSize: "1.05rem", lineHeight: "1.6" }}>
              <div><strong>Licensee:</strong> {licenseStatus.licensee || "None"}</div>
              <div><strong>Expiration:</strong> {licenseStatus.expires_at || "N/A"}</div>
              {licenseStatus.reason && (
                <div style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginTop: "4px" }}>
                  <strong>Diagnostics:</strong> {licenseStatus.reason}
                </div>
              )}
            </div>
          </div>
        )}

        {/* 4-Step Live Demo Box for Judges */}
        <div style={{ background: "#f8fafc", border: "2px dashed var(--border-color)", padding: "20px", borderRadius: "var(--radius)", marginBottom: "24px" }}>
          <h2 style={{ fontSize: "1.2rem", fontWeight: 800, marginBottom: "8px" }}>
            🏆 4-Step Live Judging Demo Quick-Runner
          </h2>
          <p style={{ fontSize: "0.95rem", color: "var(--text-muted)", marginBottom: "14px" }}>
            Follow the exact 4 evaluation steps from Student Brief Section 5 / Page 4:
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
            <button
              onClick={() => executeDemoStep("expire_now")}
              className="btn btn-outline"
              style={{ color: "#dc2626", borderColor: "#dc2626", height: "46px", fontSize: "15px" }}
              disabled={loading}
            >
              Step 2 & 3: Force Expire License
            </button>
            <button
              onClick={() => executeDemoStep("renew_now")}
              className="btn btn-primary"
              style={{ height: "46px", fontSize: "15px" }}
              disabled={loading}
            >
              Step 4: Hot-Renew License
            </button>
          </div>
        </div>

        {/* Manual Upload Section */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px", marginBottom: "8px" }}>
          <h2 style={{ fontSize: "1.2rem", fontWeight: 800, margin: 0 }}>
            Upload / Replace Signed License JSON
          </h2>
          <div style={{ display: "flex", gap: "8px" }}>
            <button
              type="button"
              onClick={() => loadPreset("expired")}
              className="btn btn-outline"
              style={{ height: "34px", padding: "0 12px", fontSize: "13px", color: "#dc2626", borderColor: "#dc2626" }}
            >
              Fill Expired JSON
            </button>
            <button
              type="button"
              onClick={() => loadPreset("renewed")}
              className="btn btn-outline"
              style={{ height: "34px", padding: "0 12px", fontSize: "13px", color: "#16a34a", borderColor: "#16a34a" }}
            >
              Fill Valid JSON
            </button>
          </div>
        </div>
        <form onSubmit={handleUpload}>
          <div className="form-group">
            <textarea
              className="form-textarea"
              rows={6}
              style={{ fontFamily: "monospace", fontSize: "14px" }}
              placeholder={`{\n  "licensee": "Demo Bank",\n  "expires_at": "2026-11-15T10:05:00+05:30",\n  "signature": "..."\n}`}
              value={jsonInput}
              onChange={(e) => setJsonInput(e.target.value)}
              required
            />
          </div>

          {msg && (
            <div
              style={{
                padding: "12px",
                borderRadius: "6px",
                marginBottom: "16px",
                fontWeight: 600,
                background: msg.type === "success" ? "#ecfdf5" : "#fee2e2",
                color: msg.type === "success" ? "#065f46" : "#991b1b",
                border: `1px solid ${msg.type === "success" ? "#10b981" : "#f87171"}`
              }}
            >
              {msg.text}
            </div>
          )}

          <button type="submit" className="btn btn-primary" style={{ width: "100%" }} disabled={loading}>
            {loading ? "Verifying Ed25519 Signature..." : "Upload & Apply License"}
          </button>
        </form>
      </div>
    </div>
  );
};
