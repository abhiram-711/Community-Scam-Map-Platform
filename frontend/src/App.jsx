import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AppProvider } from "./context/AppContext";
import { Navbar } from "./components/Navbar";
import { Footer } from "./components/Footer";

import { HomePage } from "./pages/HomePage";
import { LookupPage } from "./pages/LookupPage";
import { ReportPage } from "./pages/ReportPage";
import { MapPage } from "./pages/MapPage";
import { AlertsPage } from "./pages/AlertsPage";
import { SafetyCenterPage } from "./pages/SafetyCenterPage";
import { DisputePage } from "./pages/DisputePage";
import { ModeratorPage } from "./pages/ModeratorPage";
import { LicensePage } from "./pages/LicensePage";

export const App = () => {
  return (
    <AppProvider>
      <BrowserRouter>
        <Navbar />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/lookup" element={<LookupPage />} />
            <Route path="/report" element={<ReportPage />} />
            <Route path="/map" element={<MapPage />} />
            <Route path="/alerts" element={<AlertsPage />} />
            <Route path="/safety" element={<SafetyCenterPage />} />
            <Route path="/dispute" element={<DisputePage />} />
            <Route path="/moderator" element={<ModeratorPage />} />
            <Route path="/license" element={<LicensePage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
        <Footer />
      </BrowserRouter>
    </AppProvider>
  );
};
