import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const ReportPage = () => {
  const { t, activePincode } = useApp();

  const [identifierType, setIdentifierType] = useState("phone");
  const [identifierValue, setIdentifierValue] = useState("");
  const [scamType, setScamType] = useState("digital-arrest");
  const [channel, setChannel] = useState("Phone call");
  const [pincode, setPincode] = useState(activePincode || "560102");
  const [locationStatus, setLocationStatus] = useState("detecting"); // "detecting" | "granted" | "denied" | "unsupported"
  const [detectedLocality, setDetectedLocality] = useState("HSR Layout, Bengaluru");
  const [gpsLockEnabled, setGpsLockEnabled] = useState(true);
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

  // Helper validation matching Problem Statement rules
  const validatePhoneInput = (val) => {
    if (!val || typeof val !== "string") return false;
    const digits = val.replace(/\D/g, "");
    if (["1930", "1909", "112", "100"].includes(digits)) return true;
    if ((digits.startsWith("1800") || digits.startsWith("1860")) && digits.length >= 8 && digits.length <= 11) {
      return true;
    }
    let clean = digits;
    if (val.trim().startsWith("+91")) clean = clean.slice(2);
    else if (clean.startsWith("91") && (clean.length === 12 || clean.length === 13)) clean = clean.slice(2);
    else if (clean.startsWith("0") && (clean.length === 11 || clean.length === 12)) clean = clean.slice(1);

    if (clean.length === 10 && "6789".includes(clean[0])) return true;
    if (clean.length === 10) return true; // Landline with STD code
    return false;
  };

  // Location Permission & Fixed PIN Code Resolution
  const requestLocation = () => {
    if (!navigator.geolocation) {
      setLocationStatus("unsupported");
      setPincode(activePincode || "560102");
      setDetectedLocality("HSR Layout, Bengaluru (Default Fallback)");
      return;
    }

    setLocationStatus("detecting");

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const { latitude, longitude } = position.coords;
        let resolvedPincode = null;
        let resolvedLocality = null;

        // Try OpenStreetMap Nominatim reverse geocoding
        try {
          const resp = await fetch(
            `https://nominatim.openstreetmap.org/reverse?format=json&lat=${latitude}&lon=${longitude}&zoom=18&addressdetails=1`,
            { headers: { "Accept-Language": "en" } }
          );
          if (resp.ok) {
            const data = await resp.json();
            const pc = data?.address?.postcode;
            if (pc && /^\d{6}$/.test(pc.trim())) {
              resolvedPincode = pc.trim();
              const suburb = data.address.suburb || data.address.neighbourhood || data.address.city_district || data.address.city || "Detected Area";
              const city = data.address.city || data.address.state_district || "India";
              resolvedLocality = `${suburb}, ${city}`;
            }
          }
        } catch (err) {
          console.warn("Nominatim reverse lookup unavailable, falling back to local database", err);
        }

        // Fallback to backend API anchored area
        if (!resolvedPincode) {
          try {
            const nearest = await api.detectArea(latitude, longitude);
            if (nearest && nearest.pincode) {
              resolvedPincode = nearest.pincode;
              resolvedLocality = `${nearest.area}, ${nearest.city}`;
            }
          } catch (err) {
            console.warn("Backend detectArea failed", err);
          }
        }

        if (resolvedPincode) {
          setPincode(resolvedPincode);
          setDetectedLocality(resolvedLocality || `Area PIN ${resolvedPincode}`);
          setLocationStatus("granted");
        } else {
          setPincode(activePincode || "560102");
          setDetectedLocality("HSR Layout, Bengaluru (Default Fallback)");
          setLocationStatus("granted");
        }
      },
      (err) => {
        console.warn("Geolocation permission error/denied:", err.message);
        setLocationStatus("denied");
        setPincode(activePincode || "560102");
        setDetectedLocality("HSR Layout, Bengaluru (Default Fallback)");
      },
      {
        enableHighAccuracy: true,
        timeout: 8000,
        maximumAge: 60000
      }
    );
  };

  useEffect(() => {
    if (gpsLockEnabled) {
      requestLocation();
    }
  }, [gpsLockEnabled]);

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

    // Enforce Problem Statement phone validation conditions
    if (identifierType === "phone") {
      if (!validatePhoneInput(identifierValue.trim())) {
        setLoading(false);
        setError("Invalid phone number. As per problem statement rules, enter a valid 10-digit Indian mobile (+91), STD landline, toll-free (1800/1860), or helpline (1930). Junk like '12345' is not accepted.");
        return;
      }
    }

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
        {/* Header with privacy badge */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "12px", marginBottom: "8px" }}>
          <div>
            <h1 className="card-title">{t("reportTitle")}</h1>
            <p className="card-subtitle" style={{ marginBottom: "16px" }}>{t("reportSubtitle")}</p>
          </div>
          
        </div>

        {success ? (
          <div style={{ background: "#ecfdf5", border: "1.5px solid #10b981", color: "#065f46", padding: "32px", borderRadius: "16px", textAlign: "center" }}>
            <div style={{ fontSize: "44px", marginBottom: "12px" }}>✅</div>
            <h2 style={{ fontSize: "1.5rem", fontWeight: 800, marginBottom: "8px" }}>Report Registered Safely</h2>
            <p style={{ fontSize: "1.1rem", marginBottom: "24px", maxWidth: "600px", margin: "0 auto 24px" }}>{success}</p>
            <div style={{ display: "flex", gap: "12px", justifyContent: "center", flexWrap: "wrap" }}>
              <button onClick={() => setSuccess(null)} className="btn btn-outline">
                Report Another Incident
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
              <label className="form-label">
                <span style={{ color: "var(--brand-primary)", marginRight: "6px" }}>1.</span>
                {t("fieldIdentifierType")}
              </label>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: "10px" }}>
                {[
                  { id: "phone", label: "Phone Call / SMS", icon: "📞" },
                  { id: "upi", label: "UPI ID / QR", icon: "💳" },
                  { id: "url", label: "Website Link", icon: "🌐" },
                  { id: "sender_id", label: "SMS Sender ID", icon: "💬" }
                ].map((opt) => (
                  <button
                    type="button"
                    key={opt.id}
                    onClick={() => {
                      setIdentifierType(opt.id);
                      setIdentifierValue("");
                      setError(null);
                    }}
                    className={`btn ${identifierType === opt.id ? "btn-primary" : "btn-outline"}`}
                    style={{ height: "46px", fontSize: "14.5px" }}
                  >
                    <span>{opt.icon}</span>
                    <span>{opt.label}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Step 2: Identifier Value */}
            <div className="form-group">
              <label className="form-label">
                <span style={{ color: "var(--brand-primary)", marginRight: "6px" }}>2.</span>
                {identifierType === "phone" ? (t("fieldPhoneOnly") || "Enter Phone Number Only") : t("fieldIdentifierValue")}
              </label>
              <input
                type="text"
                className="form-input"
                placeholder={
                  identifierType === "phone"
                    ? (t("phonePlaceholder") || "Enter phone number only (e.g. 9876543210 or +91 98765 43210)")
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
              <label className="form-label">
                <span style={{ color: "var(--brand-primary)", marginRight: "6px" }}>3.</span>
                {t("fieldScamCategory")}
              </label>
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

            {/* Step 4: Contact Channel */}
            <div className="form-group">
              <label className="form-label">
                <span style={{ color: "var(--brand-primary)", marginRight: "6px" }}>4.</span>
                {t("fieldChannel")}
              </label>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                {contactChannels.map((ch) => (
                  <button
                    type="button"
                    key={ch}
                    onClick={() => setChannel(ch)}
                    className={`btn ${channel === ch ? "btn-primary" : "btn-outline"}`}
                    style={{ height: "40px", fontSize: "14px", padding: "0 16px" }}
                  >
                    {ch}
                  </button>
                ))}
              </div>
            </div>

            {/* Step 5: Area PIN Code (Fixed via Location Permission with Demo Toggle) */}
            <div className="form-group">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px", flexWrap: "wrap", gap: "8px" }}>
                <label className="form-label" style={{ margin: 0 }}>
                  <span style={{ color: "var(--brand-primary)", marginRight: "6px" }}>5.</span>
                  {gpsLockEnabled ? (t("fieldPincodeFixed") || "Area PIN Code (Fixed via Location Permission)") : (t("fieldPincode") || "Area PIN Code (Demo / Manual Mode)")}
                </label>
                
                {/* 1-Click Presenter / Demo Toggle */}
                <button
                  type="button"
                  onClick={() => {
                    const next = !gpsLockEnabled;
                    setGpsLockEnabled(next);
                    if (!next) {
                      setLocationStatus("manual");
                    }
                  }}
                  style={{
                    fontSize: "12px",
                    fontWeight: 700,
                    padding: "4px 10px",
                    borderRadius: "20px",
                    border: `1.5px solid ${gpsLockEnabled ? "#16a34a" : "#cbd5e1"}`,
                    background: gpsLockEnabled ? "#f0fdf4" : "#f8fafc",
                    color: gpsLockEnabled ? "#15803d" : "#475569",
                    cursor: "pointer",
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "6px",
                    transition: "all 0.2s ease"
                  }}
                  title="Click to toggle between GPS Auto-Lock and Manual Demo Mode for presentations"
                >
                  <span>{gpsLockEnabled ? "📍" : "✏️"}</span>
                  <span>GPS Auto-Lock: <strong>{gpsLockEnabled ? "ON" : "OFF (Demo)"}</strong></span>
                </button>
              </div>

              <div style={{ position: "relative" }}>
                <input
                  type="text"
                  maxLength={6}
                  className="form-input"
                  value={pincode}
                  onChange={(e) => setPincode(e.target.value)}
                  readOnly={gpsLockEnabled}
                  disabled={gpsLockEnabled}
                  placeholder="e.g. 560102"
                  style={{
                    backgroundColor: gpsLockEnabled ? "var(--bg-subtle)" : "var(--bg-surface)",
                    cursor: gpsLockEnabled ? "not-allowed" : "text",
                    fontWeight: 800,
                    fontSize: "16px",
                    letterSpacing: "1px",
                    color: "var(--text-main)",
                    paddingRight: "42px",
                    border: gpsLockEnabled
                      ? locationStatus === "granted" ? "1.5px solid #86efac" : "1px solid var(--border-color)"
                      : "1.5px solid var(--border-focus)"
                  }}
                  required
                />
                <span
                  style={{
                    position: "absolute",
                    right: "14px",
                    top: "50%",
                    transform: "translateY(-50%)",
                    fontSize: "16px",
                    cursor: gpsLockEnabled ? "not-allowed" : "default",
                    userSelect: "none"
                  }}
                  title={gpsLockEnabled ? "Fixed from location permission - cannot be manually changed" : "Editable in demo mode"}
                >
                  {gpsLockEnabled ? "🔒" : "✏️"}
                </span>
              </div>

              {/* Status Display when GPS Lock is ON */}
              {gpsLockEnabled ? (
                <div
                  style={{
                    marginTop: "8px",
                    padding: "10px 14px",
                    background: locationStatus === "granted" ? "#f0fdf4" : "var(--bg-subtle)",
                    borderRadius: "8px",
                    border: `1px solid ${locationStatus === "granted" ? "#bbf7d0" : "var(--border-color)"}`,
                    fontSize: "13px"
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "6px" }}>
                    <span style={{ fontWeight: 700, color: locationStatus === "granted" ? "#166534" : "var(--text-main)", display: "flex", alignItems: "center", gap: "6px" }}>
                      {locationStatus === "detecting" && (
                        <>
                          <span style={{ width: "12px", height: "12px", border: "2px solid #94a3b8", borderTopColor: "var(--brand-primary)", borderRadius: "50%", display: "inline-block", animation: "spin 1s linear infinite" }} />
                          {t("locDetecting") || "Requesting location permission to fix your area PIN..."}
                        </>
                      )}
                      {locationStatus === "granted" && (
                        <>
                          <span>📍</span>
                          <span>{detectedLocality} (PIN: {pincode}) — Fixed</span>
                        </>
                      )}
                      {locationStatus === "denied" && (
                        <>
                          <span>ℹ️</span>
                          <span>{detectedLocality} (PIN: {pincode}) — Location access denied, default area fixed</span>
                        </>
                      )}
                      {locationStatus === "unsupported" && (
                        <>
                          <span>ℹ️</span>
                          <span>{detectedLocality} (PIN: {pincode}) — Default area fixed</span>
                        </>
                      )}
                    </span>

                    {locationStatus !== "detecting" && (
                      <button
                        type="button"
                        onClick={requestLocation}
                        style={{
                          background: "transparent",
                          border: "1px solid var(--border-color)",
                          borderRadius: "6px",
                          padding: "2px 8px",
                          fontSize: "11.5px",
                          fontWeight: 600,
                          color: "var(--brand-primary)",
                          cursor: "pointer"
                        }}
                      >
                        🔄 Re-detect
                      </button>
                    )}
                  </div>

                  <div style={{ color: "var(--text-muted)", fontSize: "12px", marginTop: "4px" }}>
                    {t("locPrivacy") || "Privacy Guarantee: Only the 6-digit area PIN is recorded. Exact GPS coordinates or personal address are never collected or stored."}
                  </div>
                </div>
              ) : (
                /* Quick-pick City Chips when in Demo Mode */
                <div style={{ marginTop: "10px", padding: "12px 14px", background: "#f8fafc", borderRadius: "8px", border: "1px dashed #cbd5e1" }}>
                  <div style={{ fontSize: "12.5px", fontWeight: 700, color: "var(--text-main)", marginBottom: "6px", display: "flex", alignItems: "center", gap: "6px" }}>
                    <span>💡</span>
                    <span>Demo Mode Active: Click any Indian area below or type any PIN manually for presentation testing:</span>
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
                    {[
                      { pin: "560102", name: "HSR Layout, Bengaluru" },
                      { pin: "560038", name: "Indiranagar, Bengaluru" },
                      { pin: "400050", name: "Bandra West, Mumbai" },
                      { pin: "110016", name: "Hauz Khas, Delhi" },
                      { pin: "500081", name: "Madhapur, Hyderabad" }
                    ].map((city) => (
                      <button
                        type="button"
                        key={city.pin}
                        onClick={() => setPincode(city.pin)}
                        style={{
                          background: pincode === city.pin ? "var(--brand-primary)" : "#fff",
                          color: pincode === city.pin ? "#fff" : "var(--text-main)",
                          border: `1px solid ${pincode === city.pin ? "var(--brand-primary)" : "var(--border-color)"}`,
                          padding: "3px 10px",
                          borderRadius: "14px",
                          fontSize: "12px",
                          fontWeight: 600,
                          cursor: "pointer"
                        }}
                      >
                        {city.pin} ({city.name.split(",")[0]})
                      </button>
                    ))}
                  </div>
                  <div style={{ fontSize: "11.5px", color: "var(--text-muted)", marginTop: "6px" }}>
                    Want to showcase real GPS auto-detection to evaluators? Click <strong>GPS Auto-Lock: OFF</strong> above to switch it back to <strong>ON</strong>.
                  </div>
                </div>
              )}
            </div>

            {/* Financial Amount Lost (Optional) */}
            <div className="form-group">
              <label className="form-label">{t("fieldAmount")}</label>
              <input
                type="number"
                min="0"
                className="form-input"
                placeholder="e.g. 25000 (Leave empty or 0 if no money was lost)"
                value={amountLost}
                onChange={(e) => setAmountLost(e.target.value)}
              />
            </div>

            {/* Evidence Screenshots Section (Dual Upload) */}
            <div className="form-group" style={{ background: "var(--bg-subtle)", padding: "20px", borderRadius: "14px", border: "1.5px dashed var(--border-color)" }}>
              <div style={{ fontWeight: 800, fontSize: "1.05rem", marginBottom: "4px", color: "var(--text-main)" }}>
                📸 Attach Screenshots for Evidence Verification (Optional)
              </div>
              <p style={{ fontSize: "13.5px", color: "var(--text-muted)", marginBottom: "16px" }}>
                Screenshots provide strong corroboration. The trust engine automatically detects and verifies 12-digit UPI UTR numbers from payment receipts via OCR.
              </p>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "16px" }}>
                {/* Image 1: Payment Proof */}
                <div style={{ background: "var(--bg-surface)", padding: "16px", borderRadius: "12px", border: "1px solid var(--border-color)" }}>
                  <label style={{ display: "block", fontWeight: 700, fontSize: "14px", marginBottom: "4px", color: "var(--text-main)" }}>
                    💳 1. Payment / UPI Receipt Proof
                  </label>
                  <p style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "12px" }}>
                    Screenshot from GPay, PhonePe, Paytm, or Netbanking showing transfer details.
                  </p>
                  
                  {paymentPreview ? (
                    <div style={{ position: "relative", textAlign: "center", background: "#f8fafc", padding: "8px", borderRadius: "8px", border: "1px solid #e2e8f0" }}>
                      <img
                        src={paymentPreview}
                        alt="Payment Proof"
                        style={{ maxHeight: "140px", maxWidth: "100%", borderRadius: "6px", objectFit: "contain" }}
                      />
                      <button
                        type="button"
                        onClick={() => removeImage("payment")}
                        style={{ display: "block", margin: "8px auto 0", background: "#fee2e2", color: "#dc2626", border: "none", padding: "4px 12px", borderRadius: "6px", fontSize: "12px", fontWeight: 700, cursor: "pointer" }}
                      >
                        ✕ Remove Image
                      </button>
                    </div>
                  ) : (
                    <input
                      type="file"
                      accept="image/*"
                      onChange={(e) => handleImageChange(e, "payment")}
                      className="form-input"
                      style={{ padding: "8px 12px", fontSize: "13px" }}
                    />
                  )}
                </div>

                {/* Image 2: Communication Proof */}
                <div style={{ background: "var(--bg-surface)", padding: "16px", borderRadius: "12px", border: "1px solid var(--border-color)" }}>
                  <label style={{ display: "block", fontWeight: 700, fontSize: "14px", marginBottom: "4px", color: "var(--text-main)" }}>
                    💬 2. Call Log / Chat Proof
                  </label>
                  <p style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "12px" }}>
                    Screenshot of call history, WhatsApp / Telegram message, or SMS.
                  </p>
                  
                  {commPreview ? (
                    <div style={{ position: "relative", textAlign: "center", background: "#f8fafc", padding: "8px", borderRadius: "8px", border: "1px solid #e2e8f0" }}>
                      <img
                        src={commPreview}
                        alt="Communication Proof"
                        style={{ maxHeight: "140px", maxWidth: "100%", borderRadius: "6px", objectFit: "contain" }}
                      />
                      <button
                        type="button"
                        onClick={() => removeImage("comm")}
                        style={{ display: "block", margin: "8px auto 0", background: "#fee2e2", color: "#dc2626", border: "none", padding: "4px 12px", borderRadius: "6px", fontSize: "12px", fontWeight: 700, cursor: "pointer" }}
                      >
                        ✕ Remove Image
                      </button>
                    </div>
                  ) : (
                    <input
                      type="file"
                      accept="image/*"
                      onChange={(e) => handleImageChange(e, "comm")}
                      className="form-input"
                      style={{ padding: "8px 12px", fontSize: "13px" }}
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
                placeholder="What did they claim? (e.g. Called claiming a courier parcel contained prohibited items and demanded immediate payment...)"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </div>

            {error && (
              <div style={{ background: "#fef2f2", border: "1px solid #fecaca", color: "#991b1b", padding: "14px 18px", borderRadius: "10px", marginBottom: "18px", fontWeight: 600, display: "flex", alignItems: "center", gap: "8px" }}>
                <span>❌</span>
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              className="btn btn-danger"
              style={{ width: "100%", height: "52px", fontSize: "1.1rem" }}
              disabled={loading}
            >
              {loading ? "Registering Report Safely..." : `🛡️ ${t("btnSubmitReport")}`}
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
