/* HTTP-клиент REST API. Единственная точка обмена данными с сервером. */
(function () {
  "use strict";

  class ApiError extends Error {
    constructor(message, status) {
      super(message);
      this.name = "ApiError";
      this.status = status || null;
    }
  }

  class ApiClient {
    constructor(baseUrl = "") {
      this.baseUrl = String(baseUrl || "").replace(/\/$/, "");
      this.token = null;
    }

    setToken(token) { this.token = token || null; }

    url(path) { return this.baseUrl + path; }

    headers(json = true) {
      const result = {};
      if (json) result["Content-Type"] = "application/json";
      if (this.token) result.Authorization = "Bearer " + this.token;
      return result;
    }

    async request(method, path, options = {}) {
      let response;
      try {
        response = await fetch(this.url(path), {
          method,
          headers: this.headers(options.json !== false),
          body: options.json === false ? options.body : (options.data === undefined ? undefined : JSON.stringify(options.data)),
          credentials: "same-origin"
        });
      } catch (error) {
        throw new ApiError("Нет связи с сервером: " + error.message);
      }
      if (!response.ok) {
        let detail = "";
        try {
          const payload = await response.json();
          detail = payload.detail || "";
        } catch (_) {
          detail = await response.text().catch(() => "");
        }
        throw new ApiError(detail || ("Ошибка сервера: " + response.status), response.status);
      }
      if (response.status === 204) return null;
      const text = await response.text();
      return text ? JSON.parse(text) : null;
    }

    get(path, params = {}) {
      const query = new URLSearchParams();
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== "") query.set(key, String(value));
      });
      const suffix = query.toString();
      return this.request("GET", path + (suffix ? "?" + suffix : ""));
    }

    post(path, data = {}) { return this.request("POST", path, { data }); }
    put(path, data) { return this.request("PUT", path, { data }); }
    delete(path) { return this.request("DELETE", path); }

    login(login, password) { return this.post("/api/login", { login, password }); }
    me() { return this.get("/api/me"); }

    async download(path) {
      let response;
      try {
        response = await fetch(this.url(path), { headers: this.headers(false), credentials: "same-origin" });
      } catch (error) {
        throw new ApiError("Нет связи с сервером: " + error.message);
      }
      if (!response.ok) throw new ApiError("Не удалось получить файл: " + response.status, response.status);
      const disposition = response.headers.get("Content-Disposition") || "";
      const match = disposition.match(/filename\*?=(?:UTF-8'')?"?([^";]+)"?/i);
      const filename = decodeURIComponent((match && match[1]) || "report.bin");
      return { blob: await response.blob(), filename };
    }
  }

  window.ADS_API = { ApiClient, ApiError };
})();
