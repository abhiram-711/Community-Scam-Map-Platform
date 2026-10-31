import React from "react";
import { Link } from "react-router-dom";

export const Footer = () => {
  return (
    <footer className="footer">
      <div className="container footer-content">
        <div>
          <div style={{ fontWeight: 800, marginBottom: "6px", color: "var(--text-main)" }}>
            🛡️ Community Scam Map
          </div>
          <p style={{ maxWidth: "550px", fontSize: "0.95rem" }}>
            A privacy-first public interest platform. Reports represent community-submitted observations
            evaluated by our multi-signal trust engine. We never store personal identities or exact locations.
          </p>
        </div>

        <div>
          <div style={{ fontWeight: 700, marginBottom: "6px" }}>Official Indian Helplines</div>
          <div className="footer-links">
            <a href="tel:1930">📞 Call 1930</a>
            <a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer">
              🌐 cybercrime.gov.in
            </a>
            <a href="https://sancharsaathi.gov.in" target="_blank" rel="noopener noreferrer">
              📱 Sanchar Saathi
            </a>
          </div>
        </div>
      </div>
      <div className="container" style={{ marginTop: "20px", paddingTop: "12px", borderTop: "1px solid var(--border-color)", fontSize: "0.85rem" }}>
        © {new Date().getFullYear()} Community Scam Map • Ed25519 Cryptographically Licensed • Privacy Preserved
      </div>
    </footer>
  );
};
