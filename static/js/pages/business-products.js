import { apiGet, apiPost } from "../api/client.js";
import { createProduct, listBusinessProducts } from "../api/products.api.js";

const root = document.querySelector("[data-business-products]");
if (root) {
  const businessId = root.dataset.businessId;
  const message = root.querySelector("[data-products-message]");
  const list = root.querySelector("[data-products-list]");
  const formPanel = root.querySelector("[data-product-form-panel]");
  const form = root.querySelector("[data-product-form]");
  const formMessage = root.querySelector("[data-product-form-message]");
  const toggleForm = root.querySelector("[data-toggle-product-form]");
  const saveButton = root.querySelector("[data-save-product]");
  let access = { permissions: {}, business: {} };

  const login = () => window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
  const node = (tag, text, className) => {
    const item = document.createElement(tag);
    if (text !== undefined) item.textContent = text;
    if (className) item.className = className;
    return item;
  };
  const formatPrice = (value, currency = "RWF") =>
    `${currency} ${new Intl.NumberFormat("en-RW", { maximumFractionDigits: 0 }).format(Number(value || 0))}`;

  const load = async () => {
    if (!sessionStorage.getItem("access_token")) {
      login();
      return;
    }
    try {
      // Product management must not depend on the commerce dashboard. A missing
      // commerce_order table must not prevent catalogue reads or product creation.
      const [user, products] = await Promise.all([
        apiGet("/auth/me/"),
        listBusinessProducts(businessId),
      ]);
      const business = (user.businesses || []).find(
        (item) => String(item.id) === String(businessId),
      );
      if (!business) {
        window.location.assign(user.destination || "/access/");
        return;
      }

      const capabilities = new Set(business.capabilities || []);
      access = {
        business,
        permissions: Object.fromEntries(
          [...capabilities].map((permission) => [permission, true]),
        ),
      };
      try {
        const dashboard = await apiGet(
          `/businesses/${encodeURIComponent(businessId)}/dashboard/`,
        );
        access = dashboard;
      } catch (dashboardError) {
        // The product endpoint remains authoritative for product access.
        // Keep the product list usable if unrelated dashboard statistics fail.
        if (dashboardError.status === 401) {
          login();
          return;
        }
      }

      const permissions = access.permissions || {};
      toggleForm.hidden = permissions["product.create"] !== true;
      render(Array.isArray(products) ? products : []);
      if (message) {
        message.textContent = `${products.length} product${products.length === 1 ? "" : "s"} in this workspace.`;
      }
    } catch (error) {
      if (error.status === 401) login();
      else if (error.status === 403 || error.status === 404) {
        window.location.assign(`/businesses/${encodeURIComponent(businessId)}/manage/`);
      } else if (message) message.textContent = error.message || "Products could not be loaded.";
    }
  };

  const render = (products) => {
    list.replaceChildren();
    if (!products.length) {
      const empty = node("div", undefined, "portal-empty");
      empty.append(node("div", "◇", "portal-empty__icon"));
      empty.append(node("h2", "Your catalogue is ready"));
      empty.append(node("p", "Add your first product to start building your storefront catalogue."));
      if (access.permissions?.["product.create"]) {
        const add = node("button", "Add your first product", "portal-button portal-button--primary");
        add.type = "button";
        add.addEventListener("click", openForm);
        empty.append(add);
      }
      list.append(empty);
      return;
    }

    for (const product of products) {
      const card = node("article", undefined, "portal-product-row");
      const mark = node("span", "◇", "portal-product-row__mark");
      const details = node("div", undefined, "portal-product-row__details");
      details.append(node("strong", product.name));
      details.append(node("small", product.sku ? `SKU: ${product.sku}` : "No SKU assigned"));
      const price = node("strong", formatPrice(product.base_price, product.currency), "portal-product-row__price");
      const status = node("span", String(product.publication_status || "DRAFT").toLowerCase(), "portal-business-card__status");
      const actions = node("div", undefined, "portal-product-row__actions");

      if (
        product.publication_status === "PUBLISHED" &&
        access.permissions?.["product.unpublish"]
      ) {
        const action = node("button", "Unpublish", "portal-button portal-button--quiet");
        action.type = "button";
        action.addEventListener("click", () => changePublication(product, "unpublish", action));
        actions.append(action);
      } else if (
        product.publication_status !== "ARCHIVED" &&
        access.permissions?.["product.publish"] &&
        access.business?.approval_status === "APPROVED" &&
        access.business?.publication_status === "PUBLISHED"
      ) {
        const action = node("button", "Publish", "portal-button portal-button--primary");
        action.type = "button";
        action.addEventListener("click", () => changePublication(product, "publish", action));
        actions.append(action);
      }

      if (
        product.publication_status !== "ARCHIVED" &&
        access.permissions?.["product.delete"]
      ) {
        const archive = node("button", "Archive", "portal-text-link");
        archive.type = "button";
        archive.addEventListener("click", () => archiveProduct(product, archive));
        actions.append(archive);
      }

      card.append(mark, details, price, status, actions);
      list.append(card);
    }
  };

  const openForm = () => {
    formPanel.hidden = false;
    form?.elements.namedItem("name")?.focus();
  };
  const closeForm = () => {
    formPanel.hidden = true;
    form?.reset();
    formMessage.textContent = "";
  };

  toggleForm?.addEventListener("click", openForm);
  root.querySelector("[data-cancel-product]")?.addEventListener("click", closeForm);

  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    saveButton.disabled = true;
    saveButton.textContent = "Saving…";
    formMessage.textContent = "";
    const values = new FormData(form);
    const payload = {
      name: String(values.get("name") || "").trim(),
      sku: String(values.get("sku") || "").trim(),
      base_price: String(values.get("base_price") || "").trim(),
      currency: "RWF",
      brand: String(values.get("brand") || "").trim(),
      short_description: String(values.get("short_description") || "").trim(),
      description: String(values.get("description") || "").trim(),
    };
    try {
      await createProduct(businessId, payload);
      closeForm();
      await load();
    } catch (error) {
      if (error.status === 401) login();
      else formMessage.textContent = error.message || "Product could not be saved.";
    } finally {
      saveButton.disabled = false;
      saveButton.textContent = "Save product";
    }
  });

  const changePublication = async (product, action, button) => {
    button.disabled = true;
    try {
      await apiPost(
        `/businesses/${encodeURIComponent(businessId)}/products/${encodeURIComponent(product.id)}/${action}/`,
        {},
      );
      await load();
    } catch (error) {
      button.disabled = false;
      if (message) message.textContent = error.message || "Product publication could not be changed.";
    }
  };

  const archiveProduct = async (product, button) => {
    if (!window.confirm(`Archive “${product.name}”? It will no longer be available in the storefront.`)) return;
    button.disabled = true;
    try {
      await apiPost(
        `/businesses/${encodeURIComponent(businessId)}/products/${encodeURIComponent(product.id)}/archive/`,
        {},
      );
      await load();
    } catch (error) {
      button.disabled = false;
      if (message) message.textContent = error.message || "Product could not be archived.";
    }
  };

  root.querySelector("[data-logout]")?.addEventListener("click", () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");
    sessionStorage.removeItem("user");
    window.location.assign("/login/");
  });

  load();
}
