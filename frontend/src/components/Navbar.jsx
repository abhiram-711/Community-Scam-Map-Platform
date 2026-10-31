import React from "react";
import { Link, useLocation } from "react-router-dom";
import { useApp } from "../context/AppContext";

export const Navbar = () => {
  const { lang, setLang, elderlyMode, setElderlyMode, t, licenseExpired } = useApp();
  const location = useLocation();

  const navItems = [
    { path: "/", label: t("navHome") },
    { path: "/lookup", label: t("navLookup") },
    { path: "/report", label: t("navReport") },
    { path: "/map", label: t("navMap") },
    { path: "/alerts", label: t("navAlerts") },
    { path: "/safety", label: t("navSafety") },
    { path: "/dispute", label: t("navDispute") },
    { path: "/moderator", label: t("navModerator") },
    { path: "/license", label: t("navLicense") }
  ];

  return (
    <header className="header">
      <div className="container">
        <div className="nav-top">
          <Link to="/" className="brand-link">
            <div className="brand-icon">🛡️</div>
            <span>{t("appName")}</span>
          </Link>

          <div className="nav-controls">
            <a href="tel:1930" className="helpline-pill" title="Call National Cybercrime Helpline 1930">
              🚨 <span>1930 Helpline</span>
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
            >
              👓 {t("accessibilityToggle")}
            </button>
          </div>
        </div>

        <nav className="nav-links">
          {navItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`nav-tab ${location.pathname === item.path ? "active" : ""}`}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </div>

      {licenseExpired && (
        <div className="license-banner">
          ⚠️ <span>{t("licenseExpiredTitle")} — {t("licenseExpiredDesc")}</span>
          <Link to="/license" style={{ textDecoration: "none" }}>
            <button>{t("btnUploadLicense")}</button>
          </Link>
        </div>
      )}
    </header>
  );
};
