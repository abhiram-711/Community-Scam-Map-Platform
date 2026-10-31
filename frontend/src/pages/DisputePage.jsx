import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const DisputePage = () => {
  const { t } = useApp();

  const [identifierType, setIdentifierType] = useState("phone");
  const [identifierValue, setIdentifierValue] = useState("");
  const [claimantName, setClaimantName] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [proofNote, setProofNote] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [submittedChallenge, setSubmittedChallenge] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    const payload = {
      identifier_type: identifierType,
      identifier_value: identifierValue.trim(),
      claimant_name: claimantName.trim(),
      contact_email: contactEmail.trim(),
      proof_note: proofNote.trim()
    };

    try {
      const resp = await api.submitChallenge(payload);
      setSubmittedChallenge({
        id: resp.challenge_id,
        status: resp.status,
        identifier: identifierValue
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ maxWidth: "1280px" }}>
      <div className="card">
        <h1 className="card-title">Commercial & Identity Dispute Registration</h1>
        <p className="card-subtitle">
          If your legitimate store, business number, UPI, or website link has been mistakenly reported,
          you may file a formal challenge for moderator review.
        </p>

        {submittedChallenge ? (
          <div style={{ background: "#eff6ff", border: "2px solid #3b82f6", color: "#1e40af", padding: "24px", borderRadius: "var(--radius)", textAlign: "center" }}>
            <div style={{ fontSize: "40px", marginBottom: "8px" }}>⚖️</div>
            <h2 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "8px" }}>Dispute Under Active Review</h2>
            <p style={{ fontSize: "1.05rem", marginBottom: "16px" }}>
              Case Reference: <strong>{submittedChallenge.id}</strong>
              <br />
              Status: <span style={{ textTransform: "uppercase", fontWeight: 800 }}>{submittedChallenge.status}</span>
            </p>
            <div style={{ background: "white", padding: "14px", borderRadius: "8px", border: "1px solid #bfdbfe", textAlign: "left", marginBottom: "20px" }}>
              <strong>Protection Applied:</strong> While this dispute is under review, our trust engine guarantees that this identifier (<em>{submittedChallenge.identifier}</em>) will <strong>NEVER</strong> be labeled as "Known Scam" on public lookups.
            </div>
            <Link to="/lookup" className="btn btn-primary">
              Verify Lookup Status
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label className="form-label">1. Identifier Type</label>
              <select
                className="form-select"
                value={identifierType}
                onChange={(e) => setIdentifierType(e.target.value)}
              >
                <option value="phone">Business Phone / Landline</option>
                <option value="upi">Merchant UPI ID</option>
                <option value="url">Commercial Website URL</option>
                <option value="sender_id">SMS Sender ID</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">2. Identifier Value</label>
              <input
                type="text"
                className="form-input"
                placeholder="e.g. +91 80 4100 2233 or freshbakes@okaxis"
                value={identifierValue}
                onChange={(e) => setIdentifierValue(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">3. Registered Business / Claimant Name</label>
              <input
                type="text"
                className="form-input"
                placeholder="e.g. Fresh Bakes Indiranagar"
                value={claimantName}
                onChange={(e) => setClaimantName(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">4. Official Business Email</label>
              <input
                type="email"
                className="form-input"
                placeholder="owner@freshbakes.com"
                value={contactEmail}
                onChange={(e) => setContactEmail(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">5. Proof / Verification Details</label>
              <textarea
                className="form-textarea"
                rows={4}
                placeholder="Provide GSTIN, MSME registration, telecom allotment letter, or shop license reference..."
                value={proofNote}
                onChange={(e) => setProofNote(e.target.value)}
                required
              />
            </div>

            {error && (
              <div style={{ background: "#fee2e2", border: "1.5px solid #f87171", color: "#991b1b", padding: "14px", borderRadius: "8px", marginBottom: "16px" }}>
                ❌ {error}
              </div>
            )}

            <button type="submit" className="btn btn-primary" style={{ width: "100%" }} disabled={loading}>
              {loading ? "Submitting Dispute..." : "Submit Formal Dispute"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
