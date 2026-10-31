import React from "react";
import { Link, useLocation } from "react-router-dom";
import { useApp } from "../context/AppContext";

export const Navbar = () => {
  const { lang, setLang, elderlyMode, setElderlyMode, t, licenseExpired } = useApp();
  const location = useLocation();

  const navItems = [
    { path: "/", label: t("navHome"), icon: "🏠" },
    { path: "/lookup", label: t("navLookup"), icon: "🔍" },
    { path: "/report", label: t("navReport"), icon: "✍️" },
    { path: "/map", label: t("navMap"), icon: "🗺️" },
    { path: "/alerts", label: t("navAlerts"), icon: "⚡" },
    { path: "/safety", label: t("navSafety"), icon: "🛡️" },
    { path: "/dispute", label: t("navDispute"), icon: "⚖️" },
    { path: "/moderator", label: t("navModerator"), icon: "⚙️" },
    { path: "/license", label: t("navLicense"), icon: "📜" }
  ];

  return (
    <header className="header">
      <div className="container">
        <div className="nav-top">
          <Link to="/" className="brand-link">
            <div className="brand-icon">🛡️</div>
            <div>
              <span>{t("appName")}</span>
              <span className="brand-pill">Verified</span>
            </div>
          </Link>

          <div className="nav-controls">
            <a
              href="tel:1930"
              className="helpline-pill"
              title="National Cybercrime Emergency Helpline 1930"
            >
              <span>🚨</span>
              <span>1930 Helpline</span>
            </a>

            <select
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="lang-select"
              aria-label="Select Language"
            >
              <option value="en">English</option>
              <option value="hi">हिंदी (Hindi)</option>
              <option value="te">తెలుగు (Telugu)</option>
            </select>

            <button
              onClick={() => setElderlyMode(!elderlyMode)}
              className={`btn-elderly-toggle ${elderlyMode ? "active" : ""}`}
              aria-pressed={elderlyMode}
              title="Toggle Large High-Contrast View for Elderly Users"
            >
              <span>👓</span>
              <span>{t("accessibilityToggle")}</span>
            </button>
          </div>
        </div>

        <nav className="nav-links" aria-label="Main Navigation">
          {navItems.map((item) => {
            const isActive = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`nav-tab ${isActive ? "active" : ""}`}
              >
                <span style={{ fontSize: "15px" }}>{item.icon}</span>
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </div>

      {licenseExpired && (
        <div className="license-banner">
          <span>⚠️</span>
          <span>{t("licenseExpiredTitle")} — {t("licenseExpiredDesc")}</span>
          <Link to="/license" style={{ textDecoration: "none" }}>
            <button>{t("btnUploadLicense")}</button>
          </Link>
        </div>
      )}
    </header>
  );
};
