import { apiGet, apiPost, apiPatch, apiDelete } from "./client.js";

const base = (businessId) => `/businesses/${encodeURIComponent(businessId)}/products/`;
export function listBusinessProducts(businessId, { page, q, ordering, signal } = {}) {
  return apiGet(base(businessId), { params: { page, q, ordering }, signal });
}
export function createProduct(businessId, payload, { signal } = {}) {
  return apiPost(base(businessId), payload, { signal });
}
export function getBusinessProduct(businessId, productId, { signal } = {}) {
  return apiGet(`${base(businessId)}${encodeURIComponent(productId)}/`, { signal });
}
export function updateProduct(businessId, productId, payload, { signal } = {}) {
  return apiPatch(`${base(businessId)}${encodeURIComponent(productId)}/`, payload, { signal });
}
export function deleteProduct(businessId, productId, { signal } = {}) {
  return apiDelete(`${base(businessId)}${encodeURIComponent(productId)}/`, { signal });
}
