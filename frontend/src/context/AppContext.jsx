import React, { createContext, useContext, useState, useEffect } from "react";
import { translations } from "../i18n/translations";
import { api } from "../api/client";

const AppContext = createContext();

export const AppProvider = ({ children }) => {
  const [lang, setLang] = useState(() => localStorage.getItem("scammap_lang") || "en");
  const [elderlyMode, setElderlyMode] = useState(() => localStorage.getItem("scammap_elderly") === "true");
  const [licenseExpired, setLicenseExpired] = useState(false);
  const [licenseInfo, setLicenseInfo] = useState(null);
  const [activePincode, setActivePincode] = useState("560102"); // Default HSR Layout

  useEffect(() => {
    localStorage.setItem("scammap_lang", lang);
  }, [lang]);

  useEffect(() => {
    localStorage.setItem("scammap_elderly", elderlyMode);
    if (elderlyMode) {
      document.body.classList.add("elderly-mode");
    } else {
      document.body.classList.remove("elderly-mode");
    }
  }, [elderlyMode]);

  // Hook API license expired events
  useEffect(() => {
    api.onLicenseExpired(() => {
      setLicenseExpired(true);
    });

    checkLicense();
    const interval = setInterval(checkLicense, 30000); // Check license regularly
    return () => clearInterval(interval);
  }, []);

  const checkLicense = async () => {
    try {
      const data = await api.getLicense();
      setLicenseInfo(data);
      if (!data.valid) {
        setLicenseExpired(true);
      } else {
        setLicenseExpired(false);
      }
    } catch (err) {
      console.warn("Could not fetch license status:", err);
    }
  };

  const t = (key) => {
    const dict = translations[lang] || translations["en"];
    return dict[key] || translations["en"][key] || key;
  };

  return (
    <AppContext.Provider
      value={{
        lang,
        setLang,
        elderlyMode,
        setElderlyMode,
        licenseExpired,
        setLicenseExpired,
        licenseInfo,
        checkLicense,
        activePincode,
        setActivePincode,
        t
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => useContext(AppContext);
