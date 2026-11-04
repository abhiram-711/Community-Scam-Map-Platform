/**
 * Community Scam Map API Client
 * Wraps backend endpoints with license expiry tracking and error formatting.
 */

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

class ApiClient {
  constructor() {
    this.onLicenseExpiredCallbacks = [];
  }

  onLicenseExpired(callback) {
    this.onLicenseExpiredCallbacks.push(callback);
  }

  triggerLicenseExpired() {
    this.onLicenseExpiredCallbacks.forEach((cb) => cb());
  }

  async request(path, options = {}) {
    const url = `${API_BASE}${path}`;
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {})
    };

    const modToken = typeof window !== "undefined" ? sessionStorage.getItem("scammap_mod_token") : null;
    if (modToken && !headers["Authorization"]) {
      headers["Authorization"] = `Bearer ${modToken}`;
    }

    try {
      const response = await fetch(url, { ...options, headers });

      if (response.status === 403) {
        const errorData = await response.json().catch(() => ({}));
        if (errorData.error === "LICENSE_EXPIRED") {
          this.triggerLicenseExpired();
          throw new Error("LICENSE_EXPIRED");
        }
      }

      if (response.status === 429) {
        throw new Error("You are submitting reports too quickly. Please wait a minute.");
      }

      const data = await response.json().catch(() => null);

      if (!response.ok) {
        const message = data?.detail?.error || data?.error || data?.detail || `HTTP Error ${response.status}`;
        throw new Error(typeof message === "string" ? message : JSON.stringify(message));
      }

      return data;
    } catch (err) {
      if (err.message !== "LICENSE_EXPIRED") {
        console.error(`API Error on ${path}:`, err);
      }
      throw err;
    }
  }

  // Core Endpoints
  async getHealth() {
    return this.request("/health");
  }

  async submitReport(payload) {
    return this.request("/reports", {
      method: "POST",
      body: JSON.stringify(payload)
    });
  }

  async lookup(type, value) {
    const encodedValue = encodeURIComponent(value);
    return this.request(`/lookup?type=${type}&value=${encodedValue}`);
  }

  async getMap(pincode = "", days = 7, radiusKm = 2.0) {
    let q = `?days=${days}&radius_km=${radiusKm}`;
    if (pincode && pincode.trim()) {
      q += `&pincode=${encodeURIComponent(pincode.trim())}`;
    }
    return this.request(`/map${q}`);
  }

  async detectArea(lat, lon) {
    return this.request(`/map/detect-area?lat=${lat}&lon=${lon}`);
  }

  async getAlerts(pincode) {
    return this.request(`/alerts?pincode=${encodeURIComponent(pincode)}`);
  }

  async submitChallenge(payload) {
    return this.request("/challenges", {
      method: "POST",
      body: JSON.stringify(payload)
    });
  }

  async resetData() {
    return this.request("/admin/reset", {
      method: "POST"
    });
  }

  async getLicense() {
    return this.request("/license");
  }

  async uploadLicense(payload) {
    return this.request("/license", {
      method: "POST",
      body: JSON.stringify(payload)
    });
  }

  // Moderator Endpoints
  async getModeratorReports(statusFilter = "") {
    let q = "";
    if (statusFilter) q = `?status_filter=${statusFilter}`;
    return this.request(`/admin/moderator/reports${q}`);
  }

  async takeModeratorAction(reportId, action, note) {
    return this.request(`/admin/moderator/reports/${reportId}/action`, {
      method: "POST",
      body: JSON.stringify({ action, note })
    });
  }

  async getModeratorChallenges(status = "") {
    let q = "";
    if (status) q = `?status=${status}`;
    return this.request(`/admin/moderator/challenges${q}`);
  }

  async reviewChallenge(challengeId, status, note) {
    return this.request(`/admin/moderator/challenges/${challengeId}/review`, {
      method: "POST",
      body: JSON.stringify({ status, note })
    });
  }

  async getModeratorStats() {
    return this.request("/admin/moderator/stats");
  }

  // Moderator 2FA OTP Authentication
  async sendAdminOtp(email) {
    return this.request("/admin/auth/send-otp", {
      method: "POST",
      body: JSON.stringify({ email })
    });
  }

  async verifyAdminOtp(email, otp) {
    return this.request("/admin/auth/verify-otp", {
      method: "POST",
      body: JSON.stringify({ email, otp })
    });
  }

  async checkAdminSession() {
    return this.request("/admin/auth/me");
  }

  async logoutAdmin() {
    return this.request("/admin/auth/logout", {
      method: "POST"
    });
  }

  // Super Admin Access Control Management
  async getAdminAccessRequests() {
    return this.request("/admin/access-requests");
  }

  async takeAccessRequestAction(requestId, action) {
    return this.request(`/admin/access-requests/${requestId}/action`, {
      method: "POST",
      body: JSON.stringify({ action })
    });
  }

  async preApproveAdminEmail(email, role = "moderator") {
    return this.request("/admin/access-requests/add", {
      method: "POST",
      body: JSON.stringify({ email, role })
    });
  }
}

export const api = new ApiClient();
