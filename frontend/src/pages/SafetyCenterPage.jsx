import React from "react";
import { useApp } from "../context/AppContext";

export const SafetyCenterPage = () => {
  const { t } = useApp();

  return (
    <div className="container" style={{ maxWidth: "1380px" }}>
      <div className="card">
        <h1 className="card-title">{t("safetyTitle")}</h1>
        <p className="card-subtitle">{t("safetySubtitle")}</p>

        {/* Emergency First Steps Card */}
        <div style={{ background: "#fef2f2", border: "1.5px solid #fecaca", borderRadius: "14px", padding: "24px", marginBottom: "28px" }}>
          <h2 style={{ fontSize: "1.3rem", fontWeight: 800, color: "#991b1b", marginBottom: "14px", display: "flex", alignItems: "center", gap: "10px" }}>
            <span>🚨</span>
            <span>{t("emergencyHeader")}</span>
          </h2>
          <div style={{ display: "grid", gap: "14px", fontSize: "15px", color: "#7f1d1d" }}>
            <div style={{ display: "flex", gap: "12px", alignItems: "flex-start", background: "rgba(255,255,255,0.7)", padding: "14px", borderRadius: "10px", border: "1px solid #fee2e2" }}>
              <span style={{ background: "#dc2626", color: "white", borderRadius: "50%", width: "28px", height: "28px", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: "13px", flexShrink: 0 }}>1</span>
              <div>
                <strong>Call the 1930 Cybercrime Helpline immediately:</strong> The first 2 hours are the critical "Golden Hours" when banks can intercept and freeze funds before fraudsters cash out at ATMs.
              </div>
            </div>

            <div style={{ display: "flex", gap: "12px", alignItems: "flex-start", background: "rgba(255,255,255,0.7)", padding: "14px", borderRadius: "10px", border: "1px solid #fee2e2" }}>
              <span style={{ background: "#dc2626", color: "white", borderRadius: "50%", width: "28px", height: "28px", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: "13px", flexShrink: 0 }}>2</span>
              <div>
                <strong>Alert your Bank & Payment Gateway:</strong> Call your bank's emergency customer care (use numbers only from the back of your debit/credit card or the verified mobile banking app) to block cards and dispute transfers.
              </div>
            </div>

            <div style={{ display: "flex", gap: "12px", alignItems: "flex-start", background: "rgba(255,255,255,0.7)", padding: "14px", borderRadius: "10px", border: "1px solid #fee2e2" }}>
              <span style={{ background: "#dc2626", color: "white", borderRadius: "50%", width: "28px", height: "28px", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: "13px", flexShrink: 0 }}>3</span>
              <div>
                <strong>Register on the Official National Portal:</strong> Lodge a formal cybercrime grievance at{" "}
                <a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer" style={{ color: "#991b1b", fontWeight: 800, textDecoration: "underline" }}>
                  cybercrime.gov.in
                </a> to receive an official FIR / complaint acknowledgement number.
              </div>
            </div>
          </div>
        </div>

        {/* Digital Arrest Deep-Dive */}
        <div style={{ background: "var(--bg-subtle)", borderRadius: "14px", padding: "24px", marginBottom: "28px", border: "1px solid var(--border-color)" }}>
          <h2 style={{ fontSize: "1.3rem", fontWeight: 800, color: "var(--text-main)", marginBottom: "10px", display: "flex", alignItems: "center", gap: "8px" }}>
            <span>🛡️</span>
            <span>{t("digitalArrestTitle")}</span>
          </h2>
          <p style={{ fontSize: "15px", lineHeight: "1.7", marginBottom: "18px", color: "var(--text-muted)" }}>
            {t("digitalArrestDesc")}
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "16px" }}>
            <div style={{ background: "var(--bg-surface)", padding: "18px", borderRadius: "12px", border: "1.5px solid #fecaca" }}>
              <h3 style={{ color: "#dc2626", fontWeight: 800, marginBottom: "6px", fontSize: "15px" }}>❌ The Lie</h3>
              <p style={{ fontSize: "14px", color: "var(--text-main)", lineHeight: "1.6" }}>
                "We found narcotics or illegal passports in a courier parcel in your name. You are under digital arrest and must keep your video camera on or the police will raid your house."
              </p>
            </div>

            <div style={{ background: "var(--bg-surface)", padding: "18px", borderRadius: "12px", border: "1.5px solid #a7f3d0" }}>
              <h3 style={{ color: "#16a34a", fontWeight: 800, marginBottom: "6px", fontSize: "15px" }}>✅ The Truth</h3>
              <p style={{ fontSize: "14px", color: "var(--text-main)", lineHeight: "1.6" }}>
                Indian police, CBI, NIA, and courts <strong>NEVER</strong> conduct arrests or trials over WhatsApp or Skype video calls. No legal authority asks you to transfer money to "RBI verification accounts".
              </p>
            </div>
          </div>
        </div>

        {/* Golden Safety Rules */}
        <h2 style={{ fontSize: "1.3rem", fontWeight: 800, marginBottom: "16px", color: "var(--text-main)" }}>
          Essential Scam Defenses
        </h2>
        <div style={{ display: "grid", gap: "12px" }}>
          {[
            {
              title: "Never Share OTPs, Passwords, or UPI PINs",
              desc: "A UPI PIN is only needed to SEND money, never to RECEIVE money or refunds. Scanning a QR code always debits your account."
            },
            {
              title: "Beware of Fake Customer Care on Google Search",
              desc: "Fraud syndicates buy Google Ads and edit Google Maps listings to plant fake helpline numbers. Always use official banking apps or the reverse side of your debit card."
            },
            {
              title: "Do Not Click KYC SMS Links",
              desc: "Banks and telecom operators never send urgent SMS links threatening to block your SIM or bank account tonight. Open the official bank app directly."
            },
            {
              title: "Work-From-Home Prepaid Task Scams",
              desc: "Schemes paying ₹100–₹500 for rating hotels or liking YouTube videos before demanding deposits for 'crypto prepaid tasks' are 100% Ponzi frauds."
            }
          ].map((item, i) => (
            <div key={i} style={{ padding: "16px 20px", border: "1px solid var(--border-color)", borderRadius: "12px", background: "var(--bg-surface)", boxShadow: "var(--shadow-sm)" }}>
              <h3 style={{ fontSize: "15.5px", fontWeight: 800, marginBottom: "4px", color: "var(--text-main)" }}>
                {i + 1}. {item.title}
              </h3>
              <p style={{ color: "var(--text-muted)", fontSize: "14px", lineHeight: "1.6" }}>{item.desc}</p>
            </div>
          ))}
        </div>

        {/* Platform Disclaimer */}
        <div style={{ marginTop: "28px", padding: "16px 20px", borderLeft: "4px solid #64748b", background: "var(--bg-subtle)", borderRadius: "8px", fontSize: "13.5px", color: "var(--text-muted)", lineHeight: "1.6" }}>
          <strong>Legal & Safety Notice:</strong> Community Scam Map is a public awareness platform designed to assist citizens in identifying unsolicited threats. Reports represent community observations scored by our automated trust engine. The platform cannot recover lost funds; if you have incurred financial loss, report immediately to 1930 and your bank.
        </div>
      </div>
    </div>
  );
};
