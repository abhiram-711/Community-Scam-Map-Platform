import React from "react";
import { Link } from "react-router-dom";

export const Footer = () => {
  return (
    <footer className="footer">
      <div className="container footer-content">
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: "8px", fontWeight: 800, marginBottom: "8px", color: "var(--text-main)", fontSize: "16px" }}>
            <span>🛡️</span>
            <span>Community Scam Map</span>
            <span style={{ fontSize: "11px", fontWeight: 700, background: "var(--bg-subtle)", padding: "2px 8px", borderRadius: "9999px", color: "var(--text-muted)" }}>
              Open Platform
            </span>
          </div>
          <p style={{ maxWidth: "560px", fontSize: "13.5px", lineHeight: "1.6", color: "var(--text-muted)" }}>
            A privacy-first public interest intelligence platform. Reports represent community-submitted observations
            evaluated by our deterministic multi-signal trust engine. We never collect or store personal identities, names, or exact reporter GPS.
          </p>
        </div>

        <div>
          <div style={{ fontWeight: 700, marginBottom: "8px", color: "var(--text-main)", fontSize: "14.5px" }}>Official Indian Emergency Resources</div>
          <div className="footer-links">
            <a href="tel:1930">📞 National Helpline: 1930</a>
            <a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer">
              🌐 cybercrime.gov.in
            </a>
            <a href="https://sancharsaathi.gov.in" target="_blank" rel="noopener noreferrer">
              📱 Sanchar Saathi
            </a>
          </div>
        </div>
      </div>
      <div className="container" style={{ marginTop: "24px", paddingTop: "16px", borderTop: "1px solid var(--border-color)", fontSize: "13px", color: "var(--text-subtle)", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
        <div>
          © {new Date().getFullYear()} Community Scam Map • Cryptographically Licensed (Ed25519) • Privacy Preserved
        </div>
        <div style={{ display: "flex", gap: "16px" }}>
          <Link to="/safety" style={{ color: "var(--text-muted)", textDecoration: "none" }}>Safety Center</Link>
          <Link to="/dispute" style={{ color: "var(--text-muted)", textDecoration: "none" }}>Merchant Disputes</Link>
          <Link to="/license" style={{ color: "var(--text-muted)", textDecoration: "none" }}>License Info</Link>
        </div>
      </div>
    </footer>
  );
};
