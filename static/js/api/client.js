// Gura Go — API client (F2: public catalog, no auth yet)
import { getApiBase } from "../core/config.js";

export class ApiError extends Error {
  constructor(message, { status, body, url } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
    this.url = url;
  }
}

export async function apiGet(path, { params, signal } = {}) {
  const base = getApiBase();
  const url = new URL(`${base}${path}`, window.location.origin);
  if (params) {
    for (const [k, v] of Object.entries(params)) {
      if (v === undefined || v === null || v === "") continue;
      url.searchParams.set(k, v);
    }
  }

  let res;
  try {
    res = await fetch(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      signal,
    });
  } catch (err) {
    if (err.name === "AbortError") throw err;
    throw new ApiError("Network error. Check your connection.", { url: url.toString() });
  }

  let body = null;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    try { body = await res.json(); } catch { /* malformed */ }
  }

  if (!res.ok) {
    // safe_exception_handler envelope: shape unknown. Read the common keys.
    const msg =
      body?.detail ||
      body?.message ||
      (Array.isArray(body?.errors) && body.errors[0]?.message) ||
      (typeof body === "string" && body) ||
      `Request failed (${res.status})`;
    throw new ApiError(msg, { status: res.status, body, url: url.toString() });
  }
  return body;
}