import { apiGet, apiPost } from "./client.js";

const platformPath = "/platform";

export function getPlatformOverview({ signal } = {}) {
  return apiGet(`${platformPath}/overview/`, { signal });
}

export function listPlatformBusinesses({ signal } = {}) {
  return apiGet(`${platformPath}/businesses/`, { signal });
}

export function listPendingBusinesses({ signal } = {}) {
  return apiGet(`${platformPath}/businesses/pending/`, { signal });
}

export function getPlatformBusiness(businessId, { signal } = {}) {
  return apiGet(`${platformPath}/businesses/${encodeURIComponent(businessId)}/`, { signal });
}

export function approveBusiness(businessId, { signal } = {}) {
  return apiPost(`${platformPath}/businesses/${encodeURIComponent(businessId)}/approve/`, {}, { signal });
}

export function rejectBusiness(businessId, reason, { signal } = {}) {
  return apiPost(
    `${platformPath}/businesses/${encodeURIComponent(businessId)}/reject/`,
    { reason },
    { signal },
  );
}

export function suspendBusiness(businessId, reason, { signal } = {}) {
  return apiPost(
    `${platformPath}/businesses/${encodeURIComponent(businessId)}/suspend/`,
    { reason },
    { signal },
  );
}

export function reinstateBusiness(businessId, { signal } = {}) {
  return apiPost(`${platformPath}/businesses/${encodeURIComponent(businessId)}/reinstate/`, {}, { signal });
}

export function listPlatformUsers({ signal } = {}) {
  return apiGet(`${platformPath}/users/`, { signal });
}
