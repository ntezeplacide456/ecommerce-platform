import { apiGet } from "./client.js";

// Confirmed from backend script + TS interfaces:
const SEARCH_PARAM   = "q";
const CATEGORY_PARAM = "category_ids";
const ORDERING_PARAM = "ordering";

export function listProducts({ page, q, category_ids, ordering, signal } = {}) {
  return apiGet("/catalog/products/", {
    params: {
      page,
      [SEARCH_PARAM]: q,
      [CATEGORY_PARAM]: category_ids,
      [ORDERING_PARAM]: ordering,
    },
    signal,
  });
}

export function getProduct(productId, { signal } = {}) {
  return apiGet(`/catalog/products/${encodeURIComponent(productId)}/`, { signal });
}

export function listCategories({ signal } = {}) {
  return apiGet("/catalog/categories/", { signal });
}

export function listBusinessProducts(businessId, { page, q, category_ids, ordering, signal } = {}) {
  return apiGet(`/catalog/businesses/${encodeURIComponent(businessId)}/products/`, {
    params: {
      page,
      [SEARCH_PARAM]: q,
      [CATEGORY_PARAM]: category_ids,
      [ORDERING_PARAM]: ordering,
    },
    signal,
  });
}