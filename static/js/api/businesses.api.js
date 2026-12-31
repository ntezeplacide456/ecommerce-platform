import { apiGet, apiPost, apiPatch } from "./client.js";

export function listBusinesses({ signal } = {}) {
  return apiGet("/businesses/", { signal });
}
export function createBusiness(payload, { signal } = {}) {
  return apiPost("/businesses/", payload, { signal });
}
export function getBusiness(businessId, { signal } = {}) {
  return apiGet(`/businesses/${encodeURIComponent(businessId)}/`, { signal });
}
export function updateBusiness(businessId, payload, { signal } = {}) {
  return apiPatch(`/businesses/${encodeURIComponent(businessId)}/`, payload, { signal });
}
export function submitBusiness(businessId, { signal } = {}) {
  return apiPost(`/businesses/${encodeURIComponent(businessId)}/submit/`, {}, { signal });
}
export function publishBusiness(businessId, { signal } = {}) {
  return apiPost(`/businesses/${encodeURIComponent(businessId)}/publish/`, {}, { signal });
}
export function unpublishBusiness(businessId, { signal } = {}) {
  return apiPost(`/businesses/${encodeURIComponent(businessId)}/unpublish/`, {}, { signal });
}
