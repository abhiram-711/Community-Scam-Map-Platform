import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const ReportPage = () => {
  const { t, activePincode } = useApp();

  const [identifierType, setIdentifierType] = useState("phone");
  const [identifierValue, setIdentifierValue] = useState("");
  const [scamType, setScamType] = useState("digital-arrest");
  const [channel, setChannel] = useState("Phone call");
  const [pincode, setPincode] = useState(activePincode);
  const [note, setNote] = useState("");
  const [amountLost, setAmountLost] = useState("");

  // Dual Image Evidence States
  const [paymentImage, setPaymentImage] = useState(null);
  const [paymentPreview, setPaymentPreview] = useState(null);
  const [commImage, setCommImage] = useState(null);
  const [commPreview, setCommPreview] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const scamCategories = [
    { id: "digital-arrest", label: "Digital arrest (Fake Police Video Call)", icon: "👮" },
    { id: "fake-kyc-link", label: "Fake Bank KYC Update Link", icon: "🔗" },
    { id: "upi-refund-qr", label: "UPI Refund QR Code Scam", icon: "📲" },
    { id: "investment-group", label: "WhatsApp Investment Group", icon: "📈" },
    { id: "courier-customs", label: "Parcel Customs / Drugs Fine", icon: "📦" },
    { id: "job-offer", label: "Work-From-Home Task Job", icon: "💼" },
    { id: "lottery-prize", label: "Lottery or Prize Win", icon: "🎁" },
    { id: "loan-app-harassment", label: "Instant Loan App Harassment", icon: "💸" },
    { id: "electricity-disconnection", label: "'Power Cut Tonight' SMS", icon: "⚡" },
    { id: "fake-customer-care", label: "Fake Customer Care Number", icon: "🎧" },
    { id: "otp-call", label: "OTP or Card Verification Call", icon: "🔐" },
    { id: "sextortion", label: "Video Call Blackmail / Extortion", icon: "📹" },
    { id: "other", label: "Other suspicious behavior", icon: "⚠️" }
  ];

  const contactChannels = [
    "Phone call",
    "SMS or WhatsApp",
    "QR code",
    "Fake website",
    "UPI request",
    "Something else"
  ];

  const handleImageChange = (e, type) => {
    const file = e.target.files[0];
    if (!file) return;

    if (!file.type.startsWith("image/")) {
      alert("Please upload a valid image file (PNG, JPG, JPEG, WEBP)");
      return;
    }

    const reader = new FileReader();
    reader.onload = (event) => {
      const dataUrl = event.target.result;
      if (type === "payment") {
        setPaymentImage(dataUrl);
        setPaymentPreview(dataUrl);
      } else {
        setCommImage(dataUrl);
        setCommPreview(dataUrl);
      }
    };
    reader.readAsDataURL(file);
  };

  const removeImage = (type) => {
    if (type === "payment") {
      setPaymentImage(null);
      setPaymentPreview(null);
    } else {
      setCommImage(null);
      setCommPreview(null);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(null);

    let reporterId = localStorage.getItem("scammap_rep_id");
    if (!reporterId) {
      reporterId = "r_" + Math.random().toString(36).substring(2, 10);
      localStorage.setItem("scammap_rep_id", reporterId);
    }

    const payload = {
      occurred_at: new Date().toISOString(),
      reporter_id: reporterId,
      ip_prefix: "103.21.58",
      channel: channel,
      scam_type: scamType,
      identifier_type: identifierType,
      identifier_value: identifierValue.trim(),
      pincode: pincode.trim(),
      note: note.trim() || undefined,
      has_screenshot: Boolean(paymentImage || commImage),
      payment_screenshot: paymentImage || undefined,
      communication_screenshot: commImage || undefined,
      amount_lost_inr: parseFloat(amountLost) || 0.0
    };

    try {
      const resp = await api.submitReport(payload);
      setSuccess(resp.merged ? t("reportSuccessMerged") : t("reportSuccess"));
      setIdentifierValue("");
      setNote("");
      setAmountLost("");
      setPaymentImage(null);
      setPaymentPreview(null);
      setCommImage(null);
      setCommPreview(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ maxWidth: "1280px" }}>
      <div className="card">
        <h1 className="card-title">{t("reportTitle")}</h1>
        <p className="card-subtitle">{t("reportSubtitle")}</p>

        {success ? (
          <div style={{ background: "#ecfdf5", border: "2px solid #10b981", color: "#065f46", padding: "24px", borderRadius: "12px", textAlign: "center" }}>
            <div style={{ fontSize: "40px", marginBottom: "10px" }}>✅</div>
            <h2 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "8px" }}>Report Registered Safely</h2>
            <p style={{ fontSize: "1.1rem", marginBottom: "20px" }}>{success}</p>
            <div style={{ display: "flex", gap: "12px", justifyContent: "center" }}>
              <button onClick={() => setSuccess(null)} className="btn btn-outline">
                Report Another
              </button>
              <Link to="/map" className="btn btn-primary">
                View Scam Map
              </Link>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            {/* Step 1: Identifier Type */}
            <div className="form-group">
              <label className="form-label">1. {t("fieldIdentifierType")}</label>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: "10px" }}>
                {[
                  { id: "phone", label: "Phone Call / SMS", icon: "📞" },
                  { id: "upi", label: "UPI ID / QR", icon: "💳" },
                  { id: "url", label: "Website Link", icon: "🌐" },
                  { id: "sender_id", label: "SMS Sender ID", icon: "💬" }
                ].map((opt) => (
                  <button
                    type="button"
                    key={opt.id}
                    onClick={() => setIdentifierType(opt.id)}
                    className={`btn ${identifierType === opt.id ? "btn-primary" : "btn-outline"}`}
                    style={{ height: "48px", fontSize: "15px" }}
                  >
                    {opt.icon} {opt.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Step 2: Identifier Value */}
            <div className="form-group">
              <label className="form-label">2. {t("fieldIdentifierValue")}</label>
              <input
                type="text"
                className="form-input"
                placeholder={
                  identifierType === "phone"
                    ? "+91 98765 43210"
                    : identifierType === "upi"
                    ? "name@okaxis"
                    : identifierType === "url"
                    ? "https://..."
                    : "HDFCBK"
                }
                value={identifierValue}
                onChange={(e) => setIdentifierValue(e.target.value)}
                required
              />
            </div>

            {/* Step 3: Scam Category */}
            <div className="form-group">
              <label className="form-label">3. {t("fieldScamCategory")}</label>
              <select
                className="form-select"
                value={scamType}
                onChange={(e) => setScamType(e.target.value)}
              >
                {scamCategories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.icon} {c.label}
                  </option>
                ))}
              </select>
            </div>

            {/* Step 4: Channel */}
            <div className="form-group">
              <label className="form-label">4. {t("fieldChannel")}</label>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                {contactChannels.map((ch) => (
                  <button
                    type="button"
                    key={ch}
                    onClick={() => setChannel(ch)}
                    className={`btn ${channel === ch ? "btn-primary" : "btn-outline"}`}
                    style={{ height: "42px", fontSize: "14px", padding: "0 16px" }}
                  >
                    {ch}
                  </button>
                ))}
              </div>
            </div>

            {/* Step 5: Area PIN Code */}
            <div className="form-group">
              <label className="form-label">5. {t("fieldPincode")}</label>
              <input
                type="text"
                maxLength={6}
                className="form-input"
                placeholder="e.g. 560102"
                value={pincode}
                onChange={(e) => setPincode(e.target.value)}
                required
              />
              <span style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginTop: "4px", display: "block" }}>
                Area only (e.g., 560102 for HSR Layout). Never your house address or GPS.
              </span>
            </div>

            {/* Financial Amount (Optional) */}
            <div className="form-group">
              <label className="form-label">{t("fieldAmount")}</label>
              <input
                type="number"
                min="0"
                className="form-input"
                placeholder="e.g. 25000 (Enter 0 if no money was lost)"
                value={amountLost}
                onChange={(e) => setAmountLost(e.target.value)}
              />
            </div>

            {/* Evidence Screenshots Section (Dual Upload) */}
            <div className="form-group" style={{ background: "var(--bg-subtle)", padding: "18px", borderRadius: "var(--radius)", border: "1.5px dashed var(--border-color)" }}>
              <div style={{ fontWeight: 800, fontSize: "1.1rem", marginBottom: "4px" }}>
                📸 Attach Screenshots for Evidence Verification
              </div>
              <p style={{ fontSize: "0.9rem", color: "var(--text-muted)", marginBottom: "16px" }}>
                Attaching authentic screenshots unlocks higher confidence and helps protect neighbors faster.
              </p>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "16px" }}>
                {/* Image 1: Payment Proof */}
                <div style={{ background: "white", padding: "14px", borderRadius: "8px", border: "1px solid var(--border-color)" }}>
                  <label style={{ display: "block", fontWeight: 700, fontSize: "0.95rem", marginBottom: "4px" }}>
                    💳 1. Payment / UPI Receipt Proof
                  </label>
                  <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "10px" }}>
                    Screenshot from GPay, PhonePe, Paytm, or Netbanking showing transfer details.
                  </p>
                  
                  {paymentPreview ? (
                    <div style={{ position: "relative", textAlign: "center" }}>
                      <img
                        src={paymentPreview}
                        alt="Payment Proof"
                        style={{ maxHeight: "140px", maxWidth: "100%", borderRadius: "6px", objectFit: "contain" }}
                      />
                      <button
                        type="button"
                        onClick={() => removeImage("payment")}
                        style={{ display: "block", margin: "6px auto 0", background: "#fee2e2", color: "#dc2626", border: "none", padding: "4px 10px", borderRadius: "4px", fontSize: "12px", fontWeight: "bold", cursor: "pointer" }}
                      >
                        ✕ Remove
                      </button>
                    </div>
                  ) : (
                    <input
                      type="file"
                      accept="image/*"
                      onChange={(e) => handleImageChange(e, "payment")}
                      className="form-input"
                      style={{ padding: "8px", fontSize: "13px" }}
                    />
                  )}
                </div>

                {/* Image 2: Communication Proof */}
                <div style={{ background: "white", padding: "14px", borderRadius: "8px", border: "1px solid var(--border-color)" }}>
                  <label style={{ display: "block", fontWeight: 700, fontSize: "0.95rem", marginBottom: "4px" }}>
                    💬 2. Call Log / Chat Proof
                  </label>
                  <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "10px" }}>
                    Screenshot of call history, WhatsApp / Telegram message, or SMS.
                  </p>
                  
                  {commPreview ? (
                    <div style={{ position: "relative", textAlign: "center" }}>
                      <img
                        src={commPreview}
                        alt="Communication Proof"
                        style={{ maxHeight: "140px", maxWidth: "100%", borderRadius: "6px", objectFit: "contain" }}
                      />
                      <button
                        type="button"
                        onClick={() => removeImage("comm")}
                        style={{ display: "block", margin: "6px auto 0", background: "#fee2e2", color: "#dc2626", border: "none", padding: "4px 10px", borderRadius: "4px", fontSize: "12px", fontWeight: "bold", cursor: "pointer" }}
                      >
                        ✕ Remove
                      </button>
                    </div>
                  ) : (
                    <input
                      type="file"
                      accept="image/*"
                      onChange={(e) => handleImageChange(e, "comm")}
                      className="form-input"
                      style={{ padding: "8px", fontSize: "13px" }}
                    />
                  )}
                </div>
              </div>
            </div>

            {/* Incident Narrative */}
            <div className="form-group">
              <label className="form-label">{t("fieldNote")}</label>
              <textarea
                className="form-textarea"
                rows={3}
                placeholder="What did they claim? (e.g. Man in police uniform called on WhatsApp claiming drugs found in courier...)"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </div>

            {error && (
              <div style={{ background: "#fee2e2", border: "1.5px solid #f87171", color: "#991b1b", padding: "14px 18px", borderRadius: "8px", marginBottom: "16px", fontWeight: 600 }}>
                ❌ {error}
              </div>
            )}

            <button type="submit" className="btn btn-danger" style={{ width: "100%", height: "56px", fontSize: "1.15rem" }} disabled={loading}>
              {loading ? "Registering..." : `🛡️ ${t("btnSubmitReport")}`}
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
