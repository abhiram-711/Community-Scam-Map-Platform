import React from "react";
import { useApp } from "../context/AppContext";

export const SafetyCenterPage = () => {
  const { t } = useApp();

  return (
    <div className="container" style={{ maxWidth: "1380px" }}>
      <div className="card">
        <h1 className="card-title">{t("safetyTitle")}</h1>
        <p className="card-subtitle">{t("safetySubtitle")}</p>

        {/* Emergency First Steps */}
        <div style={{ background: "#fef2f2", border: "2px solid #ef4444", borderRadius: "var(--radius)", padding: "24px", marginBottom: "24px" }}>
          <h2 style={{ fontSize: "1.35rem", fontWeight: 800, color: "#991b1b", marginBottom: "12px", display: "flex", alignItems: "center", gap: "10px" }}>
            🚨 {t("emergencyHeader")}
          </h2>
          <div style={{ display: "grid", gap: "12px", fontSize: "1.05rem", color: "#7f1d1d" }}>
            <div style={{ display: "flex", gap: "12px", alignItems: "flex-start" }}>
              <span style={{ background: "#dc2626", color: "white", borderRadius: "50%", width: "28px", height: "28px", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: "bold", flexShrink: 0 }}>1</span>
              <div>
                <strong>Call the 1930 Cybercrime Helpline immediately:</strong> The first 2 hours are the "Golden Hours" when banks can freeze transferred funds before cash-out.
              </div>
            </div>

            <div style={{ display: "flex", gap: "12px", alignItems: "flex-start" }}>
              <span style={{ background: "#dc2626", color: "white", borderRadius: "50%", width: "28px", height: "28px", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: "bold", flexShrink: 0 }}>2</span>
              <div>
                <strong>Alert your Bank / Payment Gateway:</strong> Call your bank's customer care (use numbers from the back of your card or official website only) to block your account and raise a dispute.
              </div>
            </div>

            <div style={{ display: "flex", gap: "12px", alignItems: "flex-start" }}>
              <span style={{ background: "#dc2626", color: "white", borderRadius: "50%", width: "28px", height: "28px", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: "bold", flexShrink: 0 }}>3</span>
              <div>
                <strong>Register on the Official National Portal:</strong> Lodge a formal grievance at{" "}
                <a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer" style={{ color: "#991b1b", fontWeight: 800, textDecoration: "underline" }}>
                  cybercrime.gov.in
                </a>.
              </div>
            </div>
          </div>
        </div>

        {/* Digital Arrest Deep-Dive */}
        <div style={{ background: "var(--bg-subtle)", borderRadius: "var(--radius)", padding: "24px", marginBottom: "24px" }}>
          <h2 style={{ fontSize: "1.35rem", fontWeight: 800, color: "var(--text-main)", marginBottom: "12px" }}>
            🛡️ {t("digitalArrestTitle")}
          </h2>
          <p style={{ fontSize: "1.05rem", lineHeight: "1.7", marginBottom: "16px" }}>
            {t("digitalArrestDesc")}
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "16px" }}>
            <div style={{ background: "white", padding: "16px", borderRadius: "8px", border: "1px solid var(--border-color)" }}>
              <h3 style={{ color: "#dc2626", fontWeight: 800, marginBottom: "6px" }}>❌ The Lie</h3>
              <p style={{ fontSize: "0.95rem" }}>
                "We found drugs/passports in a FedEx parcel in your name. You must stay on video call or you will be arrested in 15 minutes."
              </p>
            </div>

            <div style={{ background: "white", padding: "16px", borderRadius: "8px", border: "1px solid var(--border-color)" }}>
              <h3 style={{ color: "#16a34a", fontWeight: 800, marginBottom: "6px" }}>✅ The Truth</h3>
              <p style={{ fontSize: "0.95rem" }}>
                Indian law enforcement agencies do not conduct arrests or trials over video calls. No legal authority asks you to transfer money to "RBI verification accounts".
              </p>
            </div>
          </div>
        </div>

        {/* Golden Safety Rules */}
        <h2 style={{ fontSize: "1.35rem", fontWeight: 800, marginBottom: "16px" }}>
          Essential Scam Defenses
        </h2>
        <div style={{ display: "grid", gap: "14px" }}>
          {[
            {
              title: "Never Share OTPs, Passwords, or UPI PINs",
              desc: "A UPI PIN is only needed to SEND money, never to RECEIVE money or refunds."
            },
            {
              title: "Beware of Fake Customer Care on Google Search",
              desc: "Scammers upload their personal numbers as customer care for airlines, banks, and courier services. Always use numbers on your credit card or official apps."
            },
            {
              title: "Do Not Click KYC SMS Links",
              desc: "Banks never send SMS links threatening to block your SIM or account tonight. Go directly into your official mobile banking app."
            },
            {
              title: "Work-From-Home Task Scams",
              desc: "Jobs that pay ₹500 for liking YouTube videos and then ask you to deposit money in 'crypto prepaid tasks' are 100% scams."
            }
          ].map((item, i) => (
            <div key={i} style={{ padding: "16px", border: "1px solid var(--border-color)", borderRadius: "8px" }}>
              <h3 style={{ fontSize: "1.1rem", fontWeight: 800, marginBottom: "4px" }}>
                {i + 1}. {item.title}
              </h3>
              <p style={{ color: "var(--text-muted)", fontSize: "0.95rem" }}>{item.desc}</p>
            </div>
          ))}
        </div>

        {/* Platform Disclaimer */}
        <div style={{ marginTop: "30px", padding: "16px", borderLeft: "4px solid #64748b", background: "#f8fafc", fontSize: "0.9rem", color: "#475569" }}>
          <strong>Notice:</strong> Community Scam Map is an independent warning and awareness network designed to help people make safer decisions. The platform does not claim that every report is proven or that a reported person is automatically a criminal. This platform cannot recover stolen funds; please contact your bank and 1930 immediately if you have suffered financial loss.
        </div>
      </div>
    </div>
  );
};
