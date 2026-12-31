import { listPaymentMethods, createPaymentMethod, deactivatePaymentMethod } from "../api/commerce.api.js";
import { listBusinessProducts } from "../api/products.api.js";

const root = document.querySelector("[data-business-payments]");
if (root) {
  const businessId = root.dataset.businessId;
  const form = root.querySelector("[data-payment-form]");
  const list = root.querySelector("[data-payment-method-list]");
  const message = root.querySelector("[data-form-message]");
  const submit = root.querySelector("[data-submit]");
  const scope = root.querySelector("[data-scope]");
  const methodType = root.querySelector("[data-method-type]");
  const productField = root.querySelector("[data-product-field]");
  const productSelect = root.querySelector("[data-product]");
  const phoneField = root.querySelector("[data-phone-field]");
  const codeField = root.querySelector("[data-code-field]");
  let productsById = new Map();

  const requireLogin = () => {
    window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
  };

  const handleAccessError = (error) => {
    if (error.status === 401) {
      requireLogin();
      return true;
    }
    if (error.status === 403) {
      window.location.assign(`/businesses/${encodeURIComponent(businessId)}/manage/`);
      return true;
    }
    return false;
  };

  const node = (tag, text, className) => {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    if (className) element.className = className;
    return element;
  };

  function syncFields() {
    productField.hidden = scope.value !== "PRODUCT";
    phoneField.hidden = methodType.value !== "MOBILE_MONEY";
    codeField.hidden = methodType.value !== "MOMO_PAY";
    productSelect.required = scope.value === "PRODUCT";
  }

  function renderMethods(methods) {
    list.replaceChildren();
    if (!methods.length) {
      list.append(node("div", "No payment instructions configured yet.", "card text-muted"));
      return;
    }
    for (const method of methods) {
      const card = node("article", undefined, "card business-payments__method");
      const heading = node("div", undefined, "business-payments__method-heading");
      heading.append(node("h3", method.scope === "PRODUCT" ? (productsById.get(method.product)?.name || "Product payment") : "Business default", "h4"));
      heading.append(node("span", method.is_active ? "Active" : "Inactive", method.is_active ? "status status--success" : "status"));
      card.append(heading);
      card.append(node("p", method.recipient_name));
      if (method.method_type === "MOMO_PAY") card.append(node("p", `MoMo Pay code: ${method.payment_code}`));
      else card.append(node("p", `Mobile money: ${method.phone_number}`));
      if (method.instructions) card.append(node("p", method.instructions, "text-muted"));
      if (method.is_active) {
        const deactivate = node("button", "Deactivate", "btn btn--ghost btn--sm");
        deactivate.type = "button";
        deactivate.addEventListener("click", async () => {
          deactivate.disabled = true;
          try { await deactivatePaymentMethod(businessId, method.id); await loadMethods(); }
          catch (error) { deactivate.disabled = false; message.textContent = error.message; }
        });
        card.append(deactivate);
      }
      list.append(card);
    }
  }

  async function loadMethods() {
    list.replaceChildren(node("div", "Loading payment methods…", "card"));
    try {
      const methods = await listPaymentMethods(businessId);
      renderMethods(Array.isArray(methods) ? methods : []);
    } catch (error) {
      if (handleAccessError(error)) return;
      list.replaceChildren(node("div", error.message || "Could not load payment methods.", "card"));
    }
  }

  async function loadProducts() {
    try {
      const response = await listBusinessProducts(businessId, { page: 1 });
      const products = response.results || [];
      productsById = new Map(products.map((product) => [String(product.id), product]));
      for (const product of products) {
        const option = node("option", product.name);
        option.value = product.id;
        productSelect.append(option);
      }
    } catch (error) {
      if (handleAccessError(error)) return;
      message.textContent = `Products could not be loaded: ${error.message}`;
    }
  }

  scope.addEventListener("change", syncFields);
  methodType.addEventListener("change", syncFields);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    message.textContent = "";
    submit.disabled = true;
    const values = new FormData(form);
    const payload = {
      scope: values.get("scope"),
      product: values.get("scope") === "PRODUCT" ? values.get("product") : null,
      method_type: values.get("method_type"),
      recipient_name: String(values.get("recipient_name") || "").trim(),
      phone_number: values.get("method_type") === "MOBILE_MONEY" ? String(values.get("phone_number") || "").trim() : "",
      payment_code: values.get("method_type") === "MOMO_PAY" ? String(values.get("payment_code") || "").trim() : "",
      instructions: String(values.get("instructions") || "").trim(),
    };
    try {
      await createPaymentMethod(businessId, payload);
      form.reset();
      syncFields();
      message.textContent = "Payment instructions saved.";
      await loadMethods();
    } catch (error) {
      message.textContent = error.message || "Could not save payment instructions.";
    } finally {
      submit.disabled = false;
    }
  });

  syncFields();
  Promise.all([loadProducts(), loadMethods()]);
}
