import { apiGet, apiPost, apiPatch, apiDelete } from "./client.js";

const businessPath = (businessId) => `/businesses/${encodeURIComponent(businessId)}`;

export function listBusinessRoles(businessId, { signal } = {}) {
  return apiGet(`${businessPath(businessId)}/roles/`, { signal });
}

export function createBusinessRole(businessId, payload, { signal } = {}) {
  return apiPost(`${businessPath(businessId)}/roles/`, payload, { signal });
}

export function updateBusinessRole(businessId, roleId, payload, { signal } = {}) {
  return apiPatch(`${businessPath(businessId)}/roles/${encodeURIComponent(roleId)}/`, payload, { signal });
}

export function deleteBusinessRole(businessId, roleId, { signal } = {}) {
  return apiDelete(`${businessPath(businessId)}/roles/${encodeURIComponent(roleId)}/`, { signal });
}

export function listBusinessPermissions(businessId, { signal } = {}) {
  return apiGet(`${businessPath(businessId)}/permissions/`, { signal });
}

export function setBusinessRolePermissions(businessId, roleId, permissionCodes, { signal } = {}) {
  return apiPost(
    `${businessPath(businessId)}/roles/${encodeURIComponent(roleId)}/permissions/`,
    { permission_codes: permissionCodes },
    { signal },
  );
}
