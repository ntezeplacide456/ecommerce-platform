import { apiGet } from "./client.js";

// Public catalog endpoints currently return arrays (or business envelopes), not DRF
// paginated responses. Normalize them so all customer listing pages share one shape.
function normalizeList(payload) {
  if (Array.isArray(payload)) {
    return { count: payload.length, results: payload, next: null, previous: null };
  }
  if (payload && Array.isArray(payload.results)) return payload;
  if (payload && Array.isArray(payload.products)) {
    return { count: payload.products.length, results: payload.products, next: null, previous: null, business: payload.business };
  }
  return { count: 0, results: [], next: null, previous: null };
}

const SEARCH_PARAM = "q";
const CATEGORY_PARAM = "category_ids";
const ORDERING_PARAM = "ordering";

export async function listProducts({ page, q, category_ids, ordering, signal } = {}) {
  const payload = await apiGet("/catalog/products/", {
    params: { page, [SEARCH_PARAM]: q, [CATEGORY_PARAM]: category_ids, [ORDERING_PARAM]: ordering },
    signal,
  });
  return normalizeList(payload);
}

export function getProduct(productId, { signal } = {}) {
  return apiGet(`/catalog/products/${encodeURIComponent(productId)}/`, { signal });
}

export function listCategories({ signal } = {}) {
  return apiGet("/catalog/categories/", { signal });
}

export async function listBusinessProducts(businessId, { page, q, category_ids, ordering, signal } = {}) {
  const payload = await apiGet(`/catalog/businesses/${encodeURIComponent(businessId)}/products/`, {
    params: { page, [SEARCH_PARAM]: q, [CATEGORY_PARAM]: category_ids, [ORDERING_PARAM]: ordering },
    signal,
  });
  return normalizeList(payload);
}
