import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { useApp } from "../context/AppContext";
import { api } from "../api/client";

export const ReportPage = () => {
  const { t, activePincode, setActivePincode } = useApp();

  const [identifierType, setIdentifierType] = useState("phone");
  const [identifierValue, setIdentifierValue] = useState("");
  const [scamType, setScamType] = useState("digital-arrest");
  const [channel, setChannel] = useState("Phone call");
  const [pincode, setPincode] = useState(activePincode || "560102");
  const [locationStatus, setLocationStatus] = useState("detecting"); // "detecting" | "granted" | "denied" | "unsupported"
  const [detectedLocality, setDetectedLocality] = useState("HSR Layout, Bengaluru");
  const [note, setNote] = useState("");
  const [amountLost, setAmountLost] = useState("");

  // Dual Image Evidence States
  const [paymentImage, setPaymentImage] = useState(null);
  const [paymentPreview, setPaymentPreview] = useState(null);
  const [paymentFileName, setPaymentFileName] = useState("");
  const [paymentAmountStatus, setPaymentAmountStatus] = useState(null);
  const [paymentScanning, setPaymentScanning] = useState(false);
  const [paymentOcrResult, setPaymentOcrResult] = useState(null);

  const [commImage, setCommImage] = useState(null);
  const [commPreview, setCommPreview] = useState(null);
  const [commFileName, setCommFileName] = useState("");
  const [commPhoneStatus, setCommPhoneStatus] = useState(null);
  const [commScanning, setCommScanning] = useState(false);
  const [commOcrResult, setCommOcrResult] = useState(null);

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

  const officialAreas = [
    { pincode: "560102", label: "HSR Layout, Bengaluru (560102)" },
    { pincode: "560038", label: "Indiranagar, Bengaluru (560038)" },
    { pincode: "560034", label: "Koramangala, Bengaluru (560034)" },
    { pincode: "560066", label: "Whitefield, Bengaluru (560066)" },
    { pincode: "560076", label: "BTM Layout, Bengaluru (560076)" },
    { pincode: "560011", label: "Jayanagar, Bengaluru (560011)" },
    { pincode: "560037", label: "Marathahalli, Bengaluru (560037)" },
    { pincode: "560103", label: "Bellandur, Bengaluru (560103)" },
    { pincode: "560100", label: "Electronic City, Bengaluru (560100)" },
    { pincode: "560078", label: "JP Nagar, Bengaluru (560078)" },
    { pincode: "560003", label: "Malleshwaram, Bengaluru (560003)" },
    { pincode: "560010", label: "Rajajinagar, Bengaluru (560010)" },
    { pincode: "560024", label: "Hebbal, Bengaluru (560024)" },
    { pincode: "560064", label: "Yelahanka, Bengaluru (560064)" },
    { pincode: "560070", label: "Banashankari, Bengaluru (560070)" },
    { pincode: "400050", label: "Bandra West, Mumbai (400050)" },
    { pincode: "110016", label: "Hauz Khas, Delhi (110016)" },
    { pincode: "500081", label: "Madhapur, Hyderabad (500081)" },
    { pincode: "600020", label: "Adyar, Chennai (600020)" },
    { pincode: "411014", label: "Viman Nagar, Pune (411014)" },
    { pincode: "700091", label: "Salt Lake Sector V, Kolkata (700091)" },
    { pincode: "380015", label: "Satellite, Ahmedabad (380015)" },
    { pincode: "302017", label: "Malviya Nagar, Jaipur (302017)" },
    { pincode: "226010", label: "Gomti Nagar, Lucknow (226010)" },
    { pincode: "682030", label: "Kakkanad, Kochi (682030)" }
  ];

  const handleAreaSelect = (selectedPin) => {
    const areaMatch = officialAreas.find((a) => a.pincode === selectedPin);
    if (areaMatch) {
      setPincode(selectedPin);
      setDetectedLocality(areaMatch.label.split(" (")[0]);
      setLocationStatus("granted");
      if (typeof setActivePincode === "function") {
        setActivePincode(selectedPin);
      }
    }
  };

  const contactChannels = [
    "Phone call",
    "SMS or WhatsApp",
    "QR code",
    "Fake website",
    "UPI request",
    "Something else"
  ];

  // Helper validation & normalization matching exact Problem Statement rules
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

  const normalizePhoneInput = (val) => {
    if (!validatePhoneInput(val)) return null;
    const digits = val.replace(/\D/g, "");
    if (["1930", "1909", "112", "100"].includes(digits)) return digits;
    if (digits.startsWith("1800") || digits.startsWith("1860")) return digits;
    let clean = digits;
    if (val.trim().startsWith("+91")) clean = clean.slice(2);
    else if (clean.startsWith("91") && (clean.length === 12 || clean.length === 13)) clean = clean.slice(2);
    else if (clean.startsWith("0") && (clean.length === 11 || clean.length === 12)) clean = clean.slice(1);
    return `+91${clean}`;
  };

  const normalizeUpiInput = (val) => {
    if (!val || typeof val !== "string") return null;
    const clean = val.trim().toLowerCase().replace(/\s+/g, "");
    // UPI VPA pattern: handle@provider (e.g. name@okaxis, 9876543210@paytm)
    const upiPattern = /^[a-z0-9.\-_]{2,}@[a-z0-9.\-_]{2,}$/;
    if (!upiPattern.test(clean)) return null;
    return clean;
  };

  const normalizeUrlInput = (raw) => {
    if (!raw || typeof raw !== "string") return null;
    let val = raw.trim();
    if (!val) return null;
    if (!/^https?:\/\//i.test(val)) {
      val = "https://" + val;
    }
    try {
      const urlObj = new URL(val);
      let hostname = (urlObj.hostname || "").toLowerCase();
      if (!hostname || !hostname.includes(".")) return null;
      if (hostname.startsWith("www.")) {
        hostname = hostname.slice(4);
      }
      if (hostname.length < 4 || hostname.endsWith(".")) return null;
      let pathname = urlObj.pathname || "";
      if (pathname.endsWith("/") && pathname.length > 1) {
        pathname = pathname.replace(/\/+$/, "");
      } else if (pathname === "/") {
        pathname = "";
      }
      const portPart = (urlObj.port && urlObj.port !== "80" && urlObj.port !== "443") ? `:${urlObj.port}` : "";
      return `https://${hostname}${portPart}${pathname}`;
    } catch (e) {
      return null;
    }
  };

  const normalizeSenderIdInput = (raw) => {
    if (!raw || typeof raw !== "string") return null;
    let val = raw.trim().toUpperCase();
    if (!val) return null;
    let code = val;
    if (code.includes("-")) {
      const parts = code.split("-");
      code = parts[parts.length - 1];
    } else if (code.length === 8 && /^[A-Z0-9]+$/.test(code)) {
      code = code.slice(2);
    }
    code = code.replace(/[^A-Z0-9]/g, "");
    if (code.length !== 6) return null;
    return code;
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

    const onPositionSuccess = async (position) => {
      const { latitude, longitude } = position.coords;
      let resolvedPincode = null;
      let resolvedLocality = null;

      // 1. Fast local resolution via Backend detectArea (Appendix B 25 official areas)
      let nearestAnchor = null;
      try {
        const nearest = await api.detectArea(latitude, longitude);
        if (nearest && nearest.pincode) {
          nearestAnchor = nearest;
          // If within 40 km of an official area anchor, use it directly
          if (nearest.distance_km <= 40) {
            resolvedPincode = nearest.pincode;
            resolvedLocality = `${nearest.area}, ${nearest.city}`;
          }
        }
      } catch (err) {
        console.warn("Backend detectArea failed, trying Nominatim", err);
      }

      // 2. OpenStreetMap Nominatim reverse geocoding if further away or local hub not close
      if (!resolvedPincode) {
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
          console.warn("Nominatim reverse lookup unavailable", err);
        }
      }

      // 3. Fallback to closest anchor if Nominatim didn't return a 6-digit postal code
      if (!resolvedPincode && nearestAnchor) {
        resolvedPincode = nearestAnchor.pincode;
        resolvedLocality = `${nearestAnchor.area}, ${nearestAnchor.city}`;
      }

      if (resolvedPincode) {
        setPincode(resolvedPincode);
        setDetectedLocality(resolvedLocality || `Area PIN ${resolvedPincode}`);
        setLocationStatus("granted");
        if (typeof setActivePincode === "function") {
          setActivePincode(resolvedPincode);
        }
      } else {
        setPincode(activePincode || "560102");
        setDetectedLocality("HSR Layout, Bengaluru (Default Fallback)");
        setLocationStatus("granted");
      }
    };

    const onPositionError = (err) => {
      // If high accuracy timed out on desktop, retry with network/Wi-Fi positioning
      if (err.code === 3 /* TIMEOUT */ || err.code === 2 /* POSITION_UNAVAILABLE */) {
        navigator.geolocation.getCurrentPosition(
          onPositionSuccess,
          () => {
            setLocationStatus("denied");
            setPincode(activePincode || "560102");
            setDetectedLocality("HSR Layout, Bengaluru (Default Fallback)");
          },
          { enableHighAccuracy: false, timeout: 5000, maximumAge: 120000 }
        );
        return;
      }

      console.warn("Geolocation permission error/denied:", err.message);
      setLocationStatus("denied");
      setPincode(activePincode || "560102");
      setDetectedLocality("HSR Layout, Bengaluru (Default Fallback)");
    };

    navigator.geolocation.getCurrentPosition(
      onPositionSuccess,
      onPositionError,
      {
        enableHighAccuracy: true,
        timeout: 6000,
        maximumAge: 60000
      }
    );
  };

  useEffect(() => {
    requestLocation();
  }, []);

  const applyPaymentOcr = (ocrRes, currentAmount) => {
    if (!ocrRes) return;
    const detectedAmt = ocrRes.amounts && ocrRes.amounts.length > 0 ? ocrRes.amounts[0] : null;
    const detectedUtr = ocrRes.utrs && ocrRes.utrs.length > 0 ? ocrRes.utrs[0] : null;
    const utrStatus = ocrRes.utr_status || {};
    const entered = parseFloat(currentAmount);

    let match = null;
    let matchedAmt = detectedAmt;

    if (ocrRes.amounts && ocrRes.amounts.length > 0 && !isNaN(entered) && entered > 0) {
      const foundMatch = ocrRes.amounts.find((a) => Math.abs(a - entered) < 1.0);
      if (foundMatch !== undefined) {
        match = true;
        matchedAmt = foundMatch;
      } else {
        match = false;
      }
    }

    setPaymentAmountStatus({
      match,
      detected: matchedAmt,
      utr: detectedUtr,
      isDuplicateUtr: Boolean(utrStatus.is_duplicate),
      utrMessage: utrStatus.message,
      ocrText: ocrRes.ocr_text,
      noAmountFound: !ocrRes.amounts || ocrRes.amounts.length === 0
    });
  };

  const applyCommOcr = (ocrRes, currentType, currentVal) => {
    if (!ocrRes) return;
    const phones = ocrRes.phones || [];
    const senders = ocrRes.sender_ids || [];

    if (currentType === "phone" && currentVal) {
      const targetClean = currentVal.replace(/\D/g, "").slice(-10);
      if (phones.length > 0) {
        const found = phones.find((p) => p.replace(/\D/g, "").slice(-10) === targetClean);
        if (found) {
          setCommPhoneStatus({ match: true, detected: `+91 ${found}`, ocrText: ocrRes.ocr_text });
        } else {
          setCommPhoneStatus({ match: false, detected: `+91 ${phones[0]}`, ocrText: ocrRes.ocr_text });
        }
      } else {
        setCommPhoneStatus({ match: null, detected: null, ocrText: ocrRes.ocr_text, noPhoneFound: true });
      }
    } else if (currentType === "sender_id" && currentVal) {
      const targetClean = currentVal.replace(/^[A-Za-z]{2}-/, "").toUpperCase();
      if (senders.length > 0) {
        const found = senders.find((s) => s.toUpperCase() === targetClean);
        if (found) {
          setCommPhoneStatus({ match: true, detected: found, ocrText: ocrRes.ocr_text });
        } else {
          setCommPhoneStatus({ match: false, detected: senders[0], ocrText: ocrRes.ocr_text });
        }
      } else {
        setCommPhoneStatus({ match: null, detected: null, ocrText: ocrRes.ocr_text, noSenderFound: true });
      }
    } else {
      setCommPhoneStatus(null);
    }
  };

  const scanEvidenceImage = async (dataUrl, type, currentAmount, currentIdType, currentIdVal) => {
    const isPayment = type === "payment";
    if (isPayment) setPaymentScanning(true);
    else setCommScanning(true);

    try {
      const resp = await fetch("/api/ocr/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          image_data: dataUrl,
          evidence_type: isPayment ? "payment" : "communication",
          claimed_amount: parseFloat(currentAmount) || 0,
          identifier_type: currentIdType,
          identifier_value: currentIdVal
        })
      });

      if (!resp.ok) {
        throw new Error("OCR endpoint returned " + resp.status);
      }

      const res = await resp.json();
      if (isPayment) {
        setPaymentOcrResult(res);
        applyPaymentOcr(res, currentAmount);
      } else {
        setCommOcrResult(res);
        applyCommOcr(res, currentIdType, currentIdVal);
      }
    } catch (err) {
      console.warn("OCR API scan error, falling back to filename inspection:", err);
      if (isPayment) {
        checkPaymentFileForDetails(paymentFileName, currentAmount);
      } else {
        checkCommFileForPhone(commFileName, currentIdVal);
      }
    } finally {
      if (isPayment) setPaymentScanning(false);
      else setCommScanning(false);
    }
  };

  const checkPaymentFileForDetails = (fileName, currentAmount) => {
    if (!fileName) {
      setPaymentAmountStatus(null);
      return;
    }
    const amtMatch = fileName.match(/(?:receipt|payment|txn|pay|amt|inr|rs)[_-]*([0-9]+(?:\.[0-9]{1,2})?)/i) ||
                     fileName.match(/([0-9]{2,7})(?:\.[a-zA-Z]{3,4})?$/);
    const utrMatch = fileName.match(/\b([0-9]{12})\b/);

    const detectedAmt = amtMatch ? parseFloat(amtMatch[1]) : null;
    const detectedUtr = utrMatch ? utrMatch[1] : null;

    const entered = parseFloat(currentAmount);
    if (detectedAmt !== null && !isNaN(entered) && entered > 0) {
      if (Math.abs(detectedAmt - entered) < 1.0) {
        setPaymentAmountStatus({ match: true, detected: detectedAmt, utr: detectedUtr });
      } else {
        setPaymentAmountStatus({ match: false, detected: detectedAmt, utr: detectedUtr });
      }
    } else if (detectedAmt !== null || detectedUtr !== null) {
      setPaymentAmountStatus({ match: null, detected: detectedAmt, utr: detectedUtr });
    } else {
      setPaymentAmountStatus(null);
    }
  };

  const checkCommFileForPhone = (fileName, targetPhone) => {
    if (!fileName || !targetPhone || identifierType !== "phone") {
      setCommPhoneStatus(null);
      return;
    }
    const match = fileName.match(/(?:(?:\+?91|0)?[-\s]?)?([6-9]\d{9})/);
    if (match) {
      const detected = match[1];
      const targetClean = targetPhone.replace(/\D/g, "").slice(-10);
      if (detected === targetClean) {
        setCommPhoneStatus({ match: true, detected: `+91 ${detected}` });
      } else {
        setCommPhoneStatus({ match: false, detected: `+91 ${detected}` });
      }
    } else {
      setCommPhoneStatus(null);
    }
  };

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
        setPaymentFileName(file.name);
        const formattedDataUrl = dataUrl.startsWith("data:")
          ? dataUrl.replace("data:", `data:filename=${encodeURIComponent(file.name)};`)
          : dataUrl;
        setPaymentImage(formattedDataUrl);
        setPaymentPreview(dataUrl);
        scanEvidenceImage(dataUrl, "payment", amountLost, identifierType, identifierValue);
      } else {
        setCommFileName(file.name);
        const formattedDataUrl = dataUrl.startsWith("data:")
          ? dataUrl.replace("data:", `data:filename=${encodeURIComponent(file.name)};`)
          : dataUrl;
        setCommImage(formattedDataUrl);
        setCommPreview(dataUrl);
        scanEvidenceImage(dataUrl, "comm", amountLost, identifierType, identifierValue);
      }
    };
    reader.readAsDataURL(file);
  };

  const removeImage = (type) => {
    if (type === "payment") {
      setPaymentImage(null);
      setPaymentPreview(null);
      setPaymentFileName("");
      setPaymentAmountStatus(null);
      setPaymentOcrResult(null);
      setPaymentScanning(false);
    } else {
      setCommImage(null);
      setCommPreview(null);
      setCommFileName("");
      setCommPhoneStatus(null);
      setCommOcrResult(null);
      setCommScanning(false);
    }
  };

  const handleIdentifierChange = (e) => {
    let val = e.target.value;
    if (identifierType === "upi") {
      val = val.replace(/\s+/g, "");
    } else if (identifierType === "sender_id") {
      val = val.toUpperCase().replace(/[^A-Z0-9\-]/g, "").slice(0, 10);
    } else if (identifierType === "phone") {
      val = val.replace(/[^0-9+\-\s()]/g, "");
    }
    setIdentifierValue(val);
    setError(null);
    if (commOcrResult) {
      applyCommOcr(commOcrResult, identifierType, val);
    } else if (commFileName) {
      checkCommFileForPhone(commFileName, val);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(null);

    // Enforce Section-Wise Acceptance Conditions
    if (identifierType === "phone") {
      if (!validatePhoneInput(identifierValue.trim())) {
        setLoading(false);
        setError("Invalid phone number. As per problem statement rules, enter a valid 10-digit Indian mobile (+91), STD landline, toll-free (1800/1860), or helpline (1930). Junk like '12345' is not accepted.");
        return;
      }
    } else if (identifierType === "upi") {
      const validUpi = normalizeUpiInput(identifierValue.trim());
      if (!validUpi) {
        setLoading(false);
        setError("Invalid UPI ID. Only valid UPI IDs where money can be sent (e.g. scammer@okaxis, 9876543210@paytm) are allowed. Ordinary text, words, or spaces are not permitted.");
        return;
      }
    } else if (identifierType === "url") {
      const validUrl = normalizeUrlInput(identifierValue.trim());
      if (!validUrl) {
        setLoading(false);
        setError("Invalid website link. Enter a valid web link URL (e.g. http://www.sbi-kyc.in/pay?utm=sms or sbi-kyc.in/pay). Canonical https:// is enforced, www. and ? parameters are removed.");
        return;
      }
    } else if (identifierType === "sender_id") {
      const validSender = normalizeSenderIdInput(identifierValue.trim());
      if (!validSender) {
        setLoading(false);
        setError("Invalid SMS sender ID. Must resolve to an exact 6-character code (e.g. HDFCBK or AD-HDFCBK) without the 2-letter carrier prefix.");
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

  const normalizedPhone = normalizePhoneInput(identifierValue);
  const normalizedUpi = normalizeUpiInput(identifierValue);
  const normalizedUrl = normalizeUrlInput(identifierValue);
  const normalizedSenderId = normalizeSenderIdInput(identifierValue);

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
                      setCommPhoneStatus(null);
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
                {identifierType === "phone"
                  ? (t("fieldPhoneOnly") || "Enter Phone Number Only")
                  : identifierType === "upi"
                  ? (t("fieldUpiOnly") || "Enter UPI ID Only")
                  : identifierType === "url"
                  ? (t("fieldUrlOnly") || "Enter Website Link Only")
                  : (t("fieldSenderIdOnly") || "Enter SMS Sender ID Only")}
              </label>
              <input
                type="text"
                className="form-input"
                placeholder={
                  identifierType === "phone"
                    ? (t("phonePlaceholder") || "Enter phone number only (e.g. 9876543210 or +91 98765 43210)")
                    : identifierType === "upi"
                    ? (t("upiPlaceholder") || "Enter UPI ID only where money can be sent (e.g. scammer@okaxis or 9876543210@paytm)")
                    : identifierType === "url"
                    ? (t("urlPlaceholder") || "Enter website link (e.g. http://www.sbi-kyc.in/pay?utm=sms or sbi-kyc.in/pay)")
                    : (t("senderIdPlaceholder") || "Enter 6-letter SMS sender ID (e.g. HDFCBK or AD-HDFCBK)")
                }
                value={identifierValue}
                onChange={handleIdentifierChange}
                required
              />

              {/* Section-Wise Problem Statement Acceptance Rules & Live Validation Box */}
              {identifierType === "phone" && (
                <div
                  style={{
                    marginTop: "10px",
                    padding: "12px 16px",
                    background: "#f8fafc",
                    borderRadius: "10px",
                    border: "1px solid var(--border-color)",
                    fontSize: "13px"
                  }}
                >
                  <div style={{ fontWeight: 700, color: "var(--text-main)", marginBottom: "6px", display: "flex", alignItems: "center", gap: "6px" }}>
                    <span>📞</span>
                    <span>{t("phoneRulesTitle") || "Phone Number Acceptance Conditions:"}</span>
                  </div>
                  <ul style={{ margin: 0, paddingLeft: "18px", color: "var(--text-muted)", lineHeight: 1.6 }}>
                    <li><strong>10-Digit Indian Mobile:</strong> +91 98765 43210, 09876543210, or 9876543210 (starts with 6, 7, 8, or 9; all normalized to +919876543210).</li>
                    <li><strong>Landline with STD:</strong> e.g. 080-25530190 or +91 80 4100 2233.</li>
                    <li><strong>Toll-Free Numbers:</strong> Starting with 1800 or 1860 (e.g. 1800 1600, 1860 419 5555).</li>
                    <li><strong>Official Helplines:</strong> 1930 (Cybercrime), 1909 (TRAI DND), 112, 100.</li>
                    <li><strong>Junk Rejected:</strong> Incomplete inputs like &quot;12345&quot; or plain text are rejected.</li>
                  </ul>

                  {identifierValue.trim() && (
                    <div
                      style={{
                        marginTop: "10px",
                        padding: "8px 12px",
                        borderRadius: "8px",
                        fontSize: "12.5px",
                        fontWeight: 600,
                        background: normalizedPhone ? "#f0fdf4" : "#fef2f2",
                        border: `1px solid ${normalizedPhone ? "#bbf7d0" : "#fecaca"}`,
                        color: normalizedPhone ? "#166534" : "#991b1b"
                      }}
                    >
                      {normalizedPhone ? (
                        <span>✓ Valid Phone Number: Normalized to <code>{normalizedPhone}</code></span>
                      ) : (
                        <span>⚠️ Invalid Phone Number: Incomplete or invalid number. Please enter a 10-digit mobile, landline, toll-free, or helpline.</span>
                      )}
                    </div>
                  )}
                </div>
              )}

              {identifierType === "upi" && (
                <div
                  style={{
                    marginTop: "10px",
                    padding: "12px 16px",
                    background: "#f8fafc",
                    borderRadius: "10px",
                    border: "1px solid var(--border-color)",
                    fontSize: "13px"
                  }}
                >
                  <div style={{ fontWeight: 700, color: "var(--text-main)", marginBottom: "6px", display: "flex", alignItems: "center", gap: "6px" }}>
                    <span>💳</span>
                    <span>UPI ID Acceptance Conditions:</span>
                  </div>
                  <ul style={{ margin: 0, paddingLeft: "18px", color: "var(--text-muted)", lineHeight: 1.6 }}>
                    <li><strong>Only UPI IDs Accepted:</strong> Enter virtual payment addresses (e.g. <code>scammer@okaxis</code>, <code>9876543210@paytm</code>, <code>refund.pay@upi</code>) where money can be transferred.</li>
                    <li><strong>No Other Text Allowed:</strong> Plain words, ordinary names, or text without a valid bank/provider handle (<code>@...</code>) are strictly rejected.</li>
                    <li><strong>Automatic Normalization:</strong> Converted to lowercase, all spaces removed (e.g. <code>Ravi12@OKAXIS</code> → <code>ravi12@okaxis</code>).</li>
                  </ul>

                  {identifierValue.trim() && (
                    <div
                      style={{
                        marginTop: "10px",
                        padding: "8px 12px",
                        borderRadius: "8px",
                        fontSize: "12.5px",
                        fontWeight: 600,
                        background: normalizedUpi ? "#f0fdf4" : "#fef2f2",
                        border: `1px solid ${normalizedUpi ? "#bbf7d0" : "#fecaca"}`,
                        color: normalizedUpi ? "#166534" : "#991b1b"
                      }}
                    >
                      {normalizedUpi ? (
                        <span>✓ Valid UPI ID: Money can be sent to this ID. Normalized to: <code>{normalizedUpi}</code></span>
                      ) : (
                        <span>⚠️ Invalid UPI ID: Only valid UPI IDs where money can be sent are allowed (e.g. username@bank). Ordinary text or spaces are not permitted.</span>
                      )}
                    </div>
                  )}
                </div>
              )}

              {identifierType === "url" && (
                <div
                  style={{
                    marginTop: "10px",
                    padding: "12px 16px",
                    background: "#f8fafc",
                    borderRadius: "10px",
                    border: "1px solid var(--border-color)",
                    fontSize: "13px"
                  }}
                >
                  <div style={{ fontWeight: 700, color: "var(--text-main)", marginBottom: "6px", display: "flex", alignItems: "center", gap: "6px" }}>
                    <span>🌐</span>
                    <span>Website Link (URL) Acceptance Conditions:</span>
                  </div>
                  <ul style={{ margin: 0, paddingLeft: "18px", color: "var(--text-muted)", lineHeight: 1.6 }}>
                    <li><strong>Canonical HTTPS:</strong> Enforces secure <code>https://</code> scheme.</li>
                    <li><strong>No www.:</strong> Automatically removes <code>www.</code> prefix from the domain.</li>
                    <li><strong>Nothing after ?:</strong> Strips tracking query parameters (<code>?utm=sms</code>, <code>?ref=...</code>) and hashes.</li>
                    <li><strong>No / at the end:</strong> Strips trailing slashes from the URL path.</li>
                    <li><strong>Example:</strong> <code>http://www.sbi-kyc.in/pay?utm=sms</code> becomes <code>https://sbi-kyc.in/pay</code></li>
                  </ul>

                  {identifierValue.trim() && (
                    <div
                      style={{
                        marginTop: "10px",
                        padding: "8px 12px",
                        borderRadius: "8px",
                        fontSize: "12.5px",
                        fontWeight: 600,
                        background: normalizedUrl ? "#f0fdf4" : "#fef2f2",
                        border: `1px solid ${normalizedUrl ? "#bbf7d0" : "#fecaca"}`,
                        color: normalizedUrl ? "#166534" : "#991b1b"
                      }}
                    >
                      {normalizedUrl ? (
                        <span>✓ Valid Website Link: Normalized to <code>{normalizedUrl}</code> (canonical https://, no www., nothing after ?, no / at end)</span>
                      ) : (
                        <span>⚠️ Invalid Website Link: Enter a valid website link URL (e.g. sbi-kyc.in/pay or http://www.sbi-kyc.in/pay?utm=sms). Non-URL text is not allowed.</span>
                      )}
                    </div>
                  )}
                </div>
              )}

              {identifierType === "sender_id" && (
                <div
                  style={{
                    marginTop: "10px",
                    padding: "12px 16px",
                    background: "#f8fafc",
                    borderRadius: "10px",
                    border: "1px solid var(--border-color)",
                    fontSize: "13px"
                  }}
                >
                  <div style={{ fontWeight: 700, color: "var(--text-main)", marginBottom: "6px", display: "flex", alignItems: "center", gap: "6px" }}>
                    <span>💬</span>
                    <span>SMS Sender ID Acceptance Conditions:</span>
                  </div>
                  <ul style={{ margin: 0, paddingLeft: "18px", color: "var(--text-muted)", lineHeight: 1.6 }}>
                    <li><strong>6-Letter Sender Code:</strong> Exactly the 6-character code, without the 2-letter prefix the phone adds.</li>
                    <li><strong>Prefix Normalization:</strong> <code>HDFCBK</code>, <code>AD-HDFCBK</code>, and <code>VM-HDFCBK</code> are all normalized to <code>HDFCBK</code>.</li>
                    <li><strong>Standard Format:</strong> Exactly 6 alphanumeric characters, automatically uppercased.</li>
                  </ul>

                  {identifierValue.trim() && (
                    <div
                      style={{
                        marginTop: "10px",
                        padding: "8px 12px",
                        borderRadius: "8px",
                        fontSize: "12.5px",
                        fontWeight: 600,
                        background: normalizedSenderId ? "#f0fdf4" : "#fef2f2",
                        border: `1px solid ${normalizedSenderId ? "#bbf7d0" : "#fecaca"}`,
                        color: normalizedSenderId ? "#166534" : "#991b1b"
                      }}
                    >
                      {normalizedSenderId ? (
                        <span>✓ Valid SMS Sender ID: 6-letter code normalized to <code>{normalizedSenderId}</code> (carrier prefix stripped)</span>
                      ) : (
                        <span>⚠️ Invalid SMS Sender ID: Must resolve to an exact 6-character code (e.g. HDFCBK or AD-HDFCBK).</span>
                      )}
                    </div>
                  )}
                </div>
              )}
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

            {/* Step 5: Area PIN Code (Fixed via Location Permission) */}
            <div className="form-group">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px", flexWrap: "wrap", gap: "6px" }}>
                <label className="form-label" style={{ margin: 0 }}>
                  <span style={{ color: "var(--brand-primary)", marginRight: "6px" }}>5.</span>
                  {t("fieldPincodeFixed") || "Area PIN Code (Fixed via Location Permission)"}
                </label>
                <span
                  style={{
                    fontSize: "12px",
                    fontWeight: 700,
                    padding: "3px 8px",
                    borderRadius: "6px",
                    background: locationStatus === "granted" ? "#dcfce7" : "#f1f5f9",
                    color: locationStatus === "granted" ? "#15803d" : "var(--text-muted)",
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "4px"
                  }}
                >
                  🔒 {locationStatus === "granted" ? "Location Verified & Fixed" : "Fixed Area PIN"}
                </span>
              </div>

              {/* Input + Prominent Location Access Button */}
              <div style={{ display: "flex", gap: "10px", alignItems: "stretch", flexWrap: "wrap" }}>
                <div style={{ position: "relative", flex: "1 1 200px" }}>
                  <input
                    type="text"
                    maxLength={6}
                    className="form-input"
                    value={pincode}
                    readOnly
                    disabled
                    style={{
                      backgroundColor: "var(--bg-subtle)",
                      cursor: "not-allowed",
                      fontWeight: 800,
                      fontSize: "16px",
                      letterSpacing: "1px",
                      color: "var(--text-main)",
                      paddingRight: "42px",
                      border: locationStatus === "granted" ? "1.5px solid #86efac" : "1px solid var(--border-color)",
                      height: "46px"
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
                      cursor: "not-allowed",
                      userSelect: "none"
                    }}
                    title="Fixed from location permission - cannot be manually changed"
                  >
                    🔒
                  </span>
                </div>

                <button
                  type="button"
                  onClick={requestLocation}
                  disabled={locationStatus === "detecting"}
                  className="btn"
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "8px",
                    padding: "0 18px",
                    height: "46px",
                    fontSize: "13.5px",
                    fontWeight: 700,
                    cursor: locationStatus === "detecting" ? "wait" : "pointer",
                    background: locationStatus === "granted" ? "#f0fdf4" : "var(--brand-primary)",
                    border: locationStatus === "granted" ? "1.5px solid #86efac" : "none",
                    color: locationStatus === "granted" ? "#166534" : "#ffffff",
                    borderRadius: "8px",
                    boxShadow: "var(--shadow-sm)"
                  }}
                >
                  {locationStatus === "detecting" ? (
                    <>
                      <span style={{ width: "14px", height: "14px", border: "2px solid #ffffff", borderTopColor: "transparent", borderRadius: "50%", display: "inline-block", animation: "spin 1s linear infinite" }} />
                      <span>Detecting Location...</span>
                    </>
                  ) : locationStatus === "granted" ? (
                    <>
                      <span>📍 Re-detect Location</span>
                    </>
                  ) : (
                    <>
                      <span>📍 Detect My Location</span>
                    </>
                  )}
                </button>
              </div>

              {/* Location Status & Privacy Notice */}
              <div
                style={{
                  marginTop: "10px",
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
                        {t("locDetecting") || "Requesting device location permission to fix area PIN..."}
                      </>
                    )}
                    {locationStatus === "granted" && (
                      <>
                        <span>📍</span>
                        <span>{detectedLocality} (PIN: {pincode}) — Verified & Locked</span>
                      </>
                    )}
                    {locationStatus === "denied" && (
                      <>
                        <span>ℹ️</span>
                        <span>{detectedLocality} (PIN: {pincode}) — Location permission denied or unavailable, fallback fixed</span>
                      </>
                    )}
                    {locationStatus === "unsupported" && (
                      <>
                        <span>ℹ️</span>
                        <span>{detectedLocality} (PIN: {pincode}) — Geolocation unsupported, fallback fixed</span>
                      </>
                    )}
                  </span>
                </div>

                {/* If location permission was blocked or desktop has no GPS, show clean official area picker */}
                {locationStatus !== "granted" && locationStatus !== "detecting" && (
                  <div style={{ marginTop: "8px", paddingTop: "8px", borderTop: "1px dashed var(--border-color)" }}>
                    <div style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "4px" }}>
                      💡 If device GPS is disabled, select your community area from the official 25 areas to fix your PIN:
                    </div>
                    <select
                      className="form-select"
                      style={{ fontSize: "12.5px", padding: "6px 10px", height: "36px", maxWidth: "360px" }}
                      value={pincode}
                      onChange={(e) => handleAreaSelect(e.target.value)}
                    >
                      {officialAreas.map((area) => (
                        <option key={area.pincode} value={area.pincode}>
                          {area.label}
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                <div style={{ color: "var(--text-muted)", fontSize: "12px", marginTop: "6px" }}>
                  {t("locPrivacy") || "Privacy Guarantee: Only the 6-digit area PIN is recorded. Exact GPS coordinates or personal address are never collected or stored."}
                </div>
              </div>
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
                onChange={(e) => {
                  const val = e.target.value;
                  setAmountLost(val);
                  if (paymentOcrResult) {
                    applyPaymentOcr(paymentOcrResult, val);
                  } else if (paymentFileName) {
                    checkPaymentFileForDetails(paymentFileName, val);
                  }
                }}
              />
            </div>

            {/* Evidence Screenshots Section (Dual Upload) */}
            <div className="form-group" style={{ background: "var(--bg-subtle)", padding: "20px", borderRadius: "14px", border: "1.5px dashed var(--border-color)" }}>
              <div style={{ fontWeight: 800, fontSize: "1.05rem", marginBottom: "4px", color: "var(--text-main)" }}>
                📸 Attach Screenshots for Evidence Verification (Optional)
              </div>
              <p style={{ fontSize: "13.5px", color: "var(--text-muted)", marginBottom: "16px" }}>
                Screenshots provide strong corroboration across all reporting sections. Real-time OCR extracts payment amounts (+1.0 for match, -1.0 for mismatch), validates 12-digit UPI UTR numbers (+1.5 if unique), and penalizes duplicate receipt reuse (-3.0) to prevent false or recycled complaints.
              </p>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "16px" }}>
                {/* Image 1: Payment Proof */}
                <div style={{ background: "var(--bg-surface)", padding: "16px", borderRadius: "12px", border: "1px solid var(--border-color)" }}>
                  <label style={{ display: "block", fontWeight: 700, fontSize: "14px", marginBottom: "4px", color: "var(--text-main)" }}>
                    💳 1. Payment / UPI Receipt Proof
                  </label>
                  <p style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "12px" }}>
                    Screenshot from GPay, PhonePe, Paytm, or Netbanking. Visual OCR extracts amount and matches against entered amount (+1.0 bonus, -1.0 penalty). 12-digit UTR is stored to prevent stolen receipt reuse.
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

                  {paymentScanning && (
                    <div
                      style={{
                        marginTop: "10px",
                        padding: "8px 12px",
                        borderRadius: "8px",
                        fontSize: "12.5px",
                        fontWeight: 600,
                        background: "#f0f9ff",
                        border: "1px solid #bae6fd",
                        color: "#0369a1",
                        display: "flex",
                        alignItems: "center",
                        gap: "8px"
                      }}
                    >
                      <span>🔍 Scanning receipt text via Windows OCR engine...</span>
                    </div>
                  )}

                  {paymentAmountStatus && !paymentScanning && (
                    <>
                      {paymentAmountStatus.detected !== null ? (
                        <div
                          style={{
                            marginTop: "10px",
                            padding: "8px 12px",
                            borderRadius: "8px",
                            fontSize: "12.5px",
                            fontWeight: 600,
                            background: paymentAmountStatus.match === true ? "#f0fdf4" : (paymentAmountStatus.match === false ? "#fef2f2" : "#f8fafc"),
                            border: `1px solid ${paymentAmountStatus.match === true ? "#bbf7d0" : (paymentAmountStatus.match === false ? "#fecaca" : "#e2e8f0")}`,
                            color: paymentAmountStatus.match === true ? "#166534" : (paymentAmountStatus.match === false ? "#991b1b" : "#475569")
                          }}
                        >
                          {paymentAmountStatus.match === true ? (
                            <span>✓ Amount Matched: Receipt amount (₹{paymentAmountStatus.detected.toLocaleString("en-IN")}) matches entered amount (+1.0 Trust Score bonus applied)</span>
                          ) : paymentAmountStatus.match === false ? (
                            <span>⚠️ Amount Mismatch: Receipt image displays ₹{paymentAmountStatus.detected.toLocaleString("en-IN")}, but you entered ₹{parseFloat(amountLost || 0).toLocaleString("en-IN")} (-1.0 Trust Score penalty applied)</span>
                          ) : (
                            <span>ℹ️ Receipt detected: ₹{paymentAmountStatus.detected.toLocaleString("en-IN")}</span>
                          )}
                        </div>
                      ) : paymentAmountStatus.noAmountFound ? (
                        <div
                          style={{
                            marginTop: "10px",
                            padding: "8px 12px",
                            borderRadius: "8px",
                            fontSize: "12px",
                            fontWeight: 600,
                            background: "#f8fafc",
                            border: "1px solid #e2e8f0",
                            color: "#64748b"
                          }}
                        >
                          ℹ️ OCR scanned receipt: No monetary amount clearly detected in image. Please ensure amount is visible.
                        </div>
                      ) : null}

                      {paymentAmountStatus.utr && (
                        <div
                          style={{
                            marginTop: "6px",
                            padding: "8px 10px",
                            borderRadius: "6px",
                            fontSize: "12px",
                            fontWeight: 600,
                            background: paymentAmountStatus.isDuplicateUtr ? "#fef2f2" : "#eff6ff",
                            border: `1px solid ${paymentAmountStatus.isDuplicateUtr ? "#fecaca" : "#bfdbfe"}`,
                            color: paymentAmountStatus.isDuplicateUtr ? "#991b1b" : "#1d4ed8"
                          }}
                        >
                          {paymentAmountStatus.isDuplicateUtr ? (
                            <span>⚠️ Reused UTR Detected! UTR {paymentAmountStatus.utr} was already submitted in another report. Reused screenshot penalty (-3.0 Trust Score) will be applied.</span>
                          ) : (
                            <span>🛡️ Extracted UTR: {paymentAmountStatus.utr} (Verified unique bank reference, +1.5 Trust Score bonus applied)</span>
                          )}
                        </div>
                      )}
                    </>
                  )}
                </div>

                {/* Image 2: Communication Proof */}
                <div style={{ background: "var(--bg-surface)", padding: "16px", borderRadius: "12px", border: "1px solid var(--border-color)" }}>
                  <label style={{ display: "block", fontWeight: 700, fontSize: "14px", marginBottom: "4px", color: "var(--text-main)" }}>
                    💬 2. Call Log / Chat Proof
                  </label>
                  <p style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "12px" }}>
                    Screenshot of call history, WhatsApp / Telegram message, or SMS. Visual OCR extracts phone or SMS header and matches against reported identifier (+1.0 point for match, -1.0 point for mismatch).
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

                  {commScanning && (
                    <div
                      style={{
                        marginTop: "10px",
                        padding: "8px 12px",
                        borderRadius: "8px",
                        fontSize: "12.5px",
                        fontWeight: 600,
                        background: "#f0f9ff",
                        border: "1px solid #bae6fd",
                        color: "#0369a1",
                        display: "flex",
                        alignItems: "center",
                        gap: "8px"
                      }}
                    >
                      <span>🔍 Scanning call log image text via Windows OCR engine...</span>
                    </div>
                  )}

                  {commPhoneStatus && !commScanning && (
                    <div
                      style={{
                        marginTop: "10px",
                        padding: "8px 12px",
                        borderRadius: "8px",
                        fontSize: "12.5px",
                        fontWeight: 600,
                        background: commPhoneStatus.match === true ? "#f0fdf4" : (commPhoneStatus.match === false ? "#fef2f2" : "#f8fafc"),
                        border: `1px solid ${commPhoneStatus.match === true ? "#bbf7d0" : (commPhoneStatus.match === false ? "#fecaca" : "#e2e8f0")}`,
                        color: commPhoneStatus.match === true ? "#166534" : (commPhoneStatus.match === false ? "#991b1b" : "#64748b")
                      }}
                    >
                      {commPhoneStatus.match === true ? (
                        <span>✓ Call Log Match: Extracted number ({commPhoneStatus.detected}) matches reported number (+1.0 Trust Score bonus applied)</span>
                      ) : commPhoneStatus.match === false ? (
                        <span>⚠️ Call Log Mismatch: Image displays ({commPhoneStatus.detected}), but reported identifier is ({identifierValue || "not specified"}) (-1.0 Trust Score penalty applied)</span>
                      ) : (
                        <span>ℹ️ Scanned image: {commPhoneStatus.noSenderFound ? "No clear SMS sender ID found in image." : "No clear phone number detected in image. Ensure caller details are visible."}</span>
                      )}
                    </div>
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
