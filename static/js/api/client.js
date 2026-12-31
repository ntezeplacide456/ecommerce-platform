// Shared API transport. Keep response parsing and error semantics consistent across features.
import { getApiBase } from "../core/config.js";

export class ApiError extends Error {
  constructor(message, { status, body, url, requestId } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
    this.url = url;
    this.requestId = requestId;
  }
}

function accessToken() {
  return sessionStorage.getItem("access_token");
}

function messageFrom(body, status) {
  if (typeof body === "string") return body;
  if (body?.detail) return body.detail;
  if (body?.message) return body.message;
  if (body?.errors?.length) return body.errors.map((item) => item.message || String(item)).join("; ");
  if (body && typeof body === "object") {
    const first = Object.entries(body).find(([, value]) => Array.isArray(value) && value.length);
    if (first) return `${first[0]}: ${first[1].join(", ")}`;
  }
  return `Request failed (${status})`;
}

export async function apiRequest(path, { method = "GET", params, body, signal, headers = {} } = {}) {
  const url = new URL(`${getApiBase()}${path}`, window.location.origin);
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, String(value));
    }
  }
  const requestHeaders = { Accept: "application/json", ...headers };
  const token = accessToken();
  if (token) requestHeaders.Authorization = `Bearer ${token}`;

  let payload;
  if (body !== undefined) {
    const isFormData = typeof FormData !== "undefined" && body instanceof FormData;
    if (isFormData) {
      // Let the browser set multipart/form-data and its boundary.
      delete requestHeaders["Content-Type"];
      payload = body;
    } else {
      requestHeaders["Content-Type"] = "application/json";
      payload = JSON.stringify(body);
    }
  }

  let response;
  try {
    response = await fetch(url, {
      method, headers: requestHeaders, body: payload, signal, credentials: "same-origin",
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError("Network error. Check your connection.", { url: url.toString() });
  }
  const requestId = response.headers.get("X-Request-ID") || response.headers.get("X-Correlation-ID");
  let data = null;
  if (response.status !== 204) {
    const type = response.headers.get("content-type") || "";
    if (type.includes("application/json")) {
      try { data = await response.json(); } catch { data = null; }
    } else {
      try { data = await response.text(); } catch { data = null; }
    }
  }
  if (!response.ok) {
    throw new ApiError(messageFrom(data, response.status), {
      status: response.status, body: data, url: url.toString(), requestId,
    });
  }
  return data;
}

export const apiGet = (path, options = {}) => apiRequest(path, options);
export const apiPost = (path, body, options = {}) => apiRequest(path, { ...options, method: "POST", body });
export const apiPatch = (path, body, options = {}) => apiRequest(path, { ...options, method: "PATCH", body });
export const apiPut = (path, body, options = {}) => apiRequest(path, { ...options, method: "PUT", body });
export const apiDelete = (path, options = {}) => apiRequest(path, { ...options, method: "DELETE" });
