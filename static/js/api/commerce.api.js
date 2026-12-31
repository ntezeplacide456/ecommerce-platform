import { apiGet, apiPost, apiPatch, apiDelete } from "./client.js";

const businessPath = (businessId, resource) => `/businesses/${encodeURIComponent(businessId)}/${resource}/`;
export const getCart = (businessId, options = {}) => apiGet(businessPath(businessId, "cart"), options);
export const addCartItem = (businessId, productId, quantity = 1, options = {}) =>
  apiPost(businessPath(businessId, "cart"), { product_id: productId, quantity }, options);
export const removeCartItem = (businessId, productId, options = {}) =>
  apiDelete(businessPath(businessId, "cart"), { ...options, params: { product_id: productId } });
export const clearCart = (businessId, options = {}) => apiDelete(businessPath(businessId, "cart"), options);
export const checkout = (businessId, payload, options = {}) =>
  apiPost(businessPath(businessId, "checkout"), payload, options);
export const listMyOrders = (options = {}) => apiGet("/orders/", options);
export const listBusinessOrders = (businessId, options = {}) => apiGet(businessPath(businessId, "orders"), options);
export const getOrderPaymentInstructions = (orderId, options = {}) =>
  apiGet(`/orders/${encodeURIComponent(orderId)}/payment-instructions/`, options);
export const submitOfflinePayment = (orderId, payload, options = {}) =>
  apiPost(`/orders/${encodeURIComponent(orderId)}/payments/`, payload, options);
export const listPaymentMethods = (businessId, options = {}) =>
  apiGet(businessPath(businessId, "payment-methods"), options);
export const createPaymentMethod = (businessId, payload, options = {}) =>
  apiPost(businessPath(businessId, "payment-methods"), payload, options);
export const updatePaymentMethod = (businessId, methodId, payload, options = {}) =>
  apiPatch(`${businessPath(businessId, "payment-methods")}${encodeURIComponent(methodId)}/`, payload, options);
export const deactivatePaymentMethod = (businessId, methodId, options = {}) =>
  apiDelete(`${businessPath(businessId, "payment-methods")}${encodeURIComponent(methodId)}/`, options);
export const listPaymentSubmissions = (businessId, options = {}) =>
  apiGet(businessPath(businessId, "payments"), options);
export const reviewPayment = (businessId, paymentId, action, note = "", options = {}) =>
  apiPost(`${businessPath(businessId, "payments")}${encodeURIComponent(paymentId)}/${action}/`, { note }, options);
