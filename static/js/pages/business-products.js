import { createProduct, listBusinessProducts } from "../api/products.api.js";

const root = document.querySelector("[data-business-products]");
if (root) {
  const businessId = root.dataset.businessId;
  const list = root.querySelector("[data-product-list]");
  const count = root.querySelector("[data-product-count]");
  const editor = root.querySelector("[data-product-editor]");
  const form = root.querySelector("[data-product-form]");
  const message = root.querySelector("[data-product-message]");
  const submit = root.querySelector("[data-save-product]");

  const el = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };

  const showError = (error) => {
    if (error.status === 401) {
      window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
      return;
    }
    const feedback = root.querySelector("[data-portal-error]");
    if (feedback) feedback.textContent = error.message || "The catalogue could not be loaded.";
  };

  async function loadProducts() {
    list.replaceChildren(el("p", "Loading products…", "portal-notice"));
    try {
      const products = await listBusinessProducts(businessId);
      count.textContent = `${products.length} products in your catalogue`;
      list.replaceChildren();
      if (!products.length) {
        list.append(el("p", "No products have been added yet.", "portal-notice"));
        return;
      }
      for (const product of products) {
        const row = el("article", undefined, "business-data-row");
        const details = el("div", undefined, "business-data-row__main");
        details.append(el("strong", product.name || "Untitled product"));
        details.append(el("small", product.sku ? `SKU: ${product.sku}` : "No SKU assigned"));
        const price = el("strong", `${product.currency || "RWF"} ${new Intl.NumberFormat("en-RW", { maximumFractionDigits: 0 }).format(Number(product.base_price || 0))}`, "business-data-row__value");
        const status = el("span", String(product.publication_status || "DRAFT").toLowerCase().replaceAll("_", " "), "business-data-row__status");
        row.append(details, price, status);
        list.append(row);
      }
    } catch (error) {
      showError(error);
      list.replaceChildren(el("p", error.message || "Products could not be loaded.", "portal-notice"));
    }
  }

  root.querySelector("[data-open-product-form]")?.addEventListener("click", () => {
    editor.hidden = !editor.hidden;
    if (!editor.hidden) root.querySelector("#product-name")?.focus();
  });
  root.querySelector("[data-cancel-product]")?.addEventListener("click", () => {
    form.reset();
    editor.hidden = true;
    message.textContent = "";
  });

  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    submit.textContent = "Creating…";
    message.textContent = "";
    const values = new FormData(form);
    const payload = {
      name: String(values.get("name") || "").trim(),
      sku: String(values.get("sku") || "").trim(),
      base_price: String(values.get("base_price") || "").trim(),
      brand: String(values.get("brand") || "").trim(),
      short_description: String(values.get("short_description") || "").trim(),
      currency: "RWF",
    };
    try {
      await createProduct(businessId, payload);
      form.reset();
      editor.hidden = true;
      await loadProducts();
    } catch (error) {
      if (error.status === 401) {
        window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
        return;
      }
      message.textContent = error.message || "The product could not be created.";
    } finally {
      submit.disabled = false;
      submit.textContent = "Create product";
    }
  });

  loadProducts();
}
