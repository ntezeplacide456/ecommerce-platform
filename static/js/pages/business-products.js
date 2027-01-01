import { apiGet, apiPost, apiPatch, apiDelete } from "../api/client.js";
import {
  createProduct, listBusinessProducts, getBusinessProduct, updateProduct,
} from "../api/products.api.js";

const root = document.querySelector("[data-business-products]");

if (root) {
  const businessId = root.dataset.businessId;
  const $ = (selector) => root.querySelector(selector);
  const endpoint = (suffix) => `/businesses/${encodeURIComponent(businessId)}/${suffix}`;
  const node = (tag, value, className) => {
    const element = document.createElement(tag);
    if (value !== undefined) element.textContent = value;
    if (className) element.className = className;
    return element;
  };
  const setMessage = (selector, value) => {
    const element = $(selector);
    if (element) element.textContent = value || "";
  };
  const resetForm = (formElement) => {
    if (formElement && typeof formElement.reset === "function") formElement.reset();
  };
  const login = () => window.location.assign(
    `/login/?next=${encodeURIComponent(window.location.pathname)}`
  );
  const formatPrice = (value, currency = "RWF") =>
    `${currency} ${new Intl.NumberFormat("en-RW", { maximumFractionDigits: 0 }).format(Number(value || 0))}`;
  const flatten = (items, depth = 0) =>
    items.flatMap((item) => [{ ...item, depth }, ...flatten(item.children || [], depth + 1)]);

  let access = { permissions: {}, business: {} };
  let products = [];
  let categories = [];
  let attributes = [];
  let promotions = [];
  let editingId = null;
  let activeVariantProduct = null;
  let editingVariantId = null;
  let editingPromotionId = null;
  let activeMediaProduct = null;
  let activeInventoryProduct = null;
  let activeInventoryVariantId = null;
  let inventoryItems = [];

  const activateSection = (name) => {
    root.querySelectorAll("[data-catalog-section]").forEach((section) => {
      section.hidden = section.dataset.catalogSection !== name;
    });
    root.querySelectorAll("[data-catalog-nav]").forEach((link) => {
      const active = link.dataset.catalogNav === name;
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
    const heading = $("[data-catalog-nav][aria-current='page']");
    if (heading) {
      const title = heading.textContent.trim();
      const pageTitle = $(".portal-intro h1");
      if (pageTitle) pageTitle.textContent = title === "Products" ? "Product catalogue" : title;
    }
  };

  root.querySelectorAll("[data-catalog-nav]").forEach((link) => {
    link.addEventListener("click", (event) => {
      event.preventDefault();
      const section = link.dataset.catalogNav;
      activateSection(section);
      history.replaceState(null, "", `#${section}`);
      if (section === "variants") loadVariants();
      if (section === "media") loadMedia();
      if (section === "promotions") loadPromotions();
    });
  });

  const renderCategoryTree = (tree) => {
    const target = $("[data-category-tree]");
    const picker = $("[data-product-categories]");
    const options = $("[data-category-options]");
    if (target) target.replaceChildren();
    if (picker) picker.replaceChildren();
    if (options) options.replaceChildren();
    const rows = flatten(tree);
    if (!rows.length && target) target.append(node("p", "No platform categories are available yet. Contact Platform Admin.", "portal-notice"));
    for (const item of rows) {
      const label = "— ".repeat(item.depth) + item.name;
      if (target) target.append(node("div", label, "portal-category-item"));
      if (picker) picker.add(new Option(label, item.id));
      if (options) {
        const wrapper = node("label", undefined, "portal-category-option");
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.value = item.id;
        checkbox.addEventListener("change", () => {
          const option = [...picker.options].find((entry) => entry.value === item.id);
          if (option) option.selected = checkbox.checked;
        });
        wrapper.append(checkbox, node("span", label));
        options.append(wrapper);
      }
    }
  };

  const syncCategoryOptions = () => {
    const selected = new Set([...$("[data-product-categories]").selectedOptions].map((option) => option.value));
    for (const checkbox of $("[data-category-options]").querySelectorAll("input[type=checkbox]")) checkbox.checked = selected.has(checkbox.value);
  };

  const loadCategories = async () => {
    categories = await apiGet(endpoint("categories/tree/"));
    renderCategoryTree(categories);
  };

  const categorySearch = $("[data-category-search]");
  if (categorySearch) {
    categorySearch.addEventListener("input", () => {
      const term = categorySearch.value.trim().toLocaleLowerCase();
      for (const option of $("[data-product-categories]").options) {
        option.hidden = Boolean(term) && !option.textContent.toLocaleLowerCase().includes(term);
      }
      for (const item of $("[data-category-options]").children) item.hidden = Boolean(term) && !item.textContent.toLocaleLowerCase().includes(term);
    });
  }

  const fillProductPickers = () => {
    const variableProducts = products.filter((product) => product.product_type === "VARIABLE");
    const picker = $("[data-variant-product-picker]");
    const mediaPicker = $("[data-media-product-picker]");
    const inventoryPicker = $("[data-inventory-product-picker]");
    for (const select of [picker, mediaPicker, inventoryPicker]) {
      if (!select) continue;
      const previous = select.value;
      select.replaceChildren();
      const choices = select === picker ? variableProducts : products;
      if (!choices.length) {
        select.add(new Option("No eligible products", ""));
        select.disabled = true;
      } else {
        select.disabled = false;
        for (const product of choices) select.add(new Option(product.name, product.id));
        if (choices.some((product) => product.id === previous)) select.value = previous;
      }
    }
    if (picker && picker.value) {
      activeVariantProduct = variableProducts.find((product) => product.id === picker.value) || null;
    } else {
      activeVariantProduct = variableProducts[0] || null;
      if (picker && activeVariantProduct) picker.value = activeVariantProduct.id;
    }
    if (mediaPicker && mediaPicker.value) {
      activeMediaProduct = products.find((product) => product.id === mediaPicker.value) || null;
    } else {
      activeMediaProduct = products[0] || null;
      if (mediaPicker && activeMediaProduct) mediaPicker.value = activeMediaProduct.id;
    }
    if (inventoryPicker && inventoryPicker.value) {
      activeInventoryProduct = products.find((product) => product.id === inventoryPicker.value) || null;
    } else {
      activeInventoryProduct = products[0] || null;
      if (inventoryPicker && activeInventoryProduct) inventoryPicker.value = activeInventoryProduct.id;
    }
  };

  const renderProducts = () => {
    const target = $("[data-products-list]");
    target.replaceChildren();
    if (!products.length) {
      const empty = node("div", undefined, "portal-empty");
      empty.append(node("h2", "Your catalogue is ready"), node("p", "Create a product and organise it using the platform categories."));
      target.append(empty);
      return;
    }
    const query = ($("[data-product-search]")?.value || "").trim().toLocaleLowerCase();
    const status = $("[data-product-status-filter]")?.value || "ALL";
    const visibleProducts = products.filter((product) => {
      const matchesQuery = !query || [product.name, product.sku, product.brand].some((value) => String(value || "").toLocaleLowerCase().includes(query));
      return matchesQuery && (status === "ALL" || product.publication_status === status);
    });
    if (!visibleProducts.length) {
      target.append(node("p", "No products match these filters. Try another search or publication status.", "portal-notice"));
      return;
    }
    for (const product of visibleProducts) {
      const card = node("article", undefined, "portal-product-row");
      const thumb = node("div", undefined, "portal-product-row__mark");
      if (product.primary_image) {
        const image = document.createElement("img");
        image.src = product.primary_image;
        image.alt = product.name;
        thumb.replaceChildren(image);
      } else {
        thumb.textContent = "◇";
      }
      const details = node("div", undefined, "portal-product-row__details");
      details.append(
        node("strong", product.name),
        node("small", `${product.sku || "SKU pending"} · ${product.product_type || "SIMPLE"}`),
        node("span", product.publication_status === "PUBLISHED" ? "Available" : product.publication_status === "DRAFT" ? "Draft" : product.publication_status === "ARCHIVED" ? "Archived" : "Unavailable", `portal-status-pill portal-status-pill--${String(product.publication_status || "draft").toLowerCase()}`),
      );
      const actions = node("div", undefined, "portal-product-row__actions");
      const addAction = (label, callback, style = "portal-button portal-button--quiet") => {
        const button = node("button", label, style);
        button.type = "button";
        button.addEventListener("click", callback);
        actions.append(button);
      };
      addAction("Edit", () => editProduct(product));
      addAction("Images", () => {
        activeMediaProduct = product;
        $("[data-media-product-picker]").value = product.id;
        activateSection("media");
        loadMedia();
      });
      addAction("Stock", async () => {
        activeInventoryProduct = product;
        $("[data-inventory-product-picker]").value = product.id;
        activateSection("inventory");
        await loadInventoryVariantOptions();
        await loadInventory();
      });
      if (product.product_type === "VARIABLE") {
        addAction("Variants", () => {
          activeVariantProduct = product;
          $("[data-variant-product-picker]").value = product.id;
          activateSection("variants");
          loadVariants();
        });
      }
      if (product.publication_status === "PUBLISHED" && access.permissions["product.unpublish"]) {
        addAction("Unpublish", () => publication(product, "unpublish"));
      } else if (product.publication_status !== "ARCHIVED" && access.permissions["product.publish"]) {
        addAction("Make available", () => publication(product, "publish"), "portal-button portal-button--primary");
      }
      if (product.publication_status !== "ARCHIVED" && access.permissions["product.delete"]) {
        addAction("Archive", () => archive(product), "portal-text-link");
      }
      card.append(
        thumb,
        details,
        node("strong", formatPrice(product.base_price, product.currency), "portal-product-row__price"),
        actions,
      );
      target.append(card);
    }
  };

  const openProductForm = () => {
    editingId = null;
    resetForm($("[data-product-form]"));
    $("[data-product-form-panel]").hidden = false;
    $("[data-product-form-title]").textContent = "Add a product";
    $("[data-save-product]").textContent = "Save product";
    setMessage("[data-product-form-message]", "");
  };

  const closeProductForm = () => {
    $("[data-product-form-panel]").hidden = true;
    resetForm($("[data-product-form]"));
    editingId = null;
    setMessage("[data-product-form-message]", "");
  };

  const editProduct = async (product) => {
    try {
      const item = await getBusinessProduct(businessId, product.id);
      editingId = item.id;
      const form = $("[data-product-form]");
      for (const key of [
        "name", "slug", "base_price", "brand", "product_type", "visibility",
        "short_description", "description", "seo_title", "seo_description",
      ]) {
        if (form.elements.namedItem(key)) form.elements.namedItem(key).value = item[key] ?? "";
      }
      const selectedPromotions = new Set(item.assigned_promotion_ids || []);
      for (const option of $("[data-product-promotions]").options) {
        option.selected = selectedPromotions.has(option.value);
      }
      const selectedAttributes = new Set(item.assigned_attribute_ids || []);
      for (const option of $("[data-product-attributes]").options) {
        option.selected = selectedAttributes.has(option.value);
      }
      const selected = new Set(item.category_ids || []);
      for (const option of $("[data-product-categories]").options) option.selected = selected.has(option.value);
      syncCategoryOptions();
      $("[data-product-form-panel]").hidden = false;
      $("[data-product-form-title]").textContent = "Edit product";
      $("[data-save-product]").textContent = "Save changes";
      setMessage("[data-product-form-message]", "");
      activateSection("products");
      $("[data-product-form-panel]").scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (error) {
      setMessage("[data-products-message]", error.message || "Product details could not be loaded.");
    }
  };

  const loadAttributes = async () => {
    const valueSelect = $("[data-variant-attributes]");
    const productAttributeSelect = $("[data-product-attributes]");
    if (productAttributeSelect) productAttributeSelect.replaceChildren();
    const parentSelect = $("[data-attribute-value-form] select[name='attribute_id']");
    const list = $("[data-attribute-list]");
    valueSelect.replaceChildren();
    parentSelect.replaceChildren();
    list.replaceChildren();
    try {
      attributes = await apiGet(endpoint("attributes/"));
      for (const attribute of attributes) {
        parentSelect.add(new Option(attribute.name, attribute.id));
        if (productAttributeSelect) productAttributeSelect.add(new Option(`${attribute.name} (${attribute.data_type})`, attribute.id));
        const values = await apiGet(endpoint(`attributes/${attribute.id}/values/`));
        for (const value of values) {
          valueSelect.add(new Option(`${attribute.name}: ${value.display_label || value.value}`, value.id));
        }
        const row = node("article", undefined, "portal-attribute-card");
        const heading = node("div", undefined, "portal-attribute-card__heading");
        heading.append(node("strong", attribute.name), node("small", `${attribute.data_type} · ${values.length} value(s)`));
        const editAttribute = node("button", "Rename", "portal-button portal-button--quiet");
        editAttribute.type = "button";
        editAttribute.addEventListener("click", async () => {
          const name = window.prompt("Attribute name", attribute.name);
          if (!name || !name.trim() || name.trim() === attribute.name) return;
          try { await apiPatch(endpoint(`attributes/${attribute.id}/`), { name: name.trim() }); await loadAttributes(); }
          catch (error) { setMessage("[data-attribute-message]", error.message || "Attribute could not be updated."); }
        });
        const removeAttribute = node("button", "Delete", "portal-text-link");
        removeAttribute.type = "button";
        removeAttribute.addEventListener("click", async () => {
          if (!window.confirm("Delete the " + attribute.name + " attribute?")) return;
          try { await apiDelete(endpoint("attributes/" + attribute.id + "/")); await loadAttributes(); }
          catch (error) { setMessage("[data-attribute-message]", error.message || "Attribute could not be deleted. It may still be assigned to products or variants."); }
        });
        heading.append(editAttribute, removeAttribute);
        const valueList = node("div", undefined, "portal-attribute-values");
        for (const value of values) {
          const chip = node("div", undefined, "portal-attribute-value");
          chip.append(node("span", value.display_label || value.value));
          const editValue = node("button", "Edit", "portal-text-link");
          editValue.type = "button";
          editValue.addEventListener("click", async () => {
            const updated = window.prompt("Attribute value", value.value);
            if (!updated || !updated.trim() || updated.trim() === value.value) return;
            try { await apiPatch(endpoint(`attributes/${attribute.id}/values/${value.id}/`), { value: updated.trim(), display_label: updated.trim() }); await loadAttributes(); }
            catch (error) { setMessage("[data-attribute-value-message]", error.message || "Value could not be updated."); }
          });
          const deleteValue = node("button", "Remove", "portal-text-link");
          deleteValue.type = "button";
          deleteValue.addEventListener("click", async () => {
            if (!window.confirm(`Remove “${value.display_label || value.value}”?`)) return;
            try { await apiDelete(endpoint(`attributes/${attribute.id}/values/${value.id}/`)); await loadAttributes(); }
            catch (error) { setMessage("[data-attribute-value-message]", error.message || "Value could not be removed."); }
          });
          chip.append(editValue, deleteValue);
          valueList.append(chip);
        }
        row.append(heading, valueList);
        list.append(row);
      }
    } catch (error) {
      if (error.status !== 403) setMessage("[data-attribute-message]", error.message || "Attributes could not be loaded.");
    }
  };

  const loadVariants = async () => {
    const target = $("[data-variant-list]");
    target.replaceChildren();
    if (!activeVariantProduct) {
      target.append(node("p", "Select a variable product to manage its variants.", "portal-notice"));
      return;
    }
    try {
      const rows = await apiGet(endpoint(`products/${activeVariantProduct.id}/variants/`));
      if (!rows.length) target.append(node("p", "No variants have been created for this product.", "portal-notice"));
      for (const variant of rows) {
        const row = node("div", undefined, "portal-product-row");
        const info = node("div", undefined, "portal-product-row__details");
        info.append(
          node("strong", variant.name || variant.sku),
          node("small", `Price: ${variant.explicit_price ?? "Uses base price"} · Adjustment: ${variant.price_adjustment}`),
        );
        const remove = node("button", "Remove", "portal-text-link");
        remove.type = "button";
        remove.addEventListener("click", async () => {
          if (!window.confirm("Delete this variant?")) return;
          try {
            await apiDelete(endpoint(`products/${activeVariantProduct.id}/variants/${variant.id}/`));
            await loadVariants();
          } catch (error) {
            setMessage("[data-variant-message]", error.message || "Variant could not be removed.");
          }
        });
        const edit = node("button", "Edit", "portal-button portal-button--quiet");
        edit.type = "button";
        edit.addEventListener("click", () => {
          editingVariantId = variant.id;
          const form = $("[data-variant-form]");
          for (const field of ["name", "barcode", "price_adjustment", "explicit_price"]) form.elements.namedItem(field).value = variant[field] ?? "";
          const selected = new Set(variant.selected_attribute_value_ids || []);
          for (const option of $("[data-variant-attributes]").options) option.selected = selected.has(option.value);
          $("[data-save-variant]").textContent = "Save variant";
          form.scrollIntoView({ behavior: "smooth", block: "center" });
        });
        row.append(info, edit, remove);
        target.append(row);
      }
    } catch (error) {
      setMessage("[data-variant-message]", error.message || "Variants could not be loaded.");
    }
  };

  const loadMedia = async () => {
    const target = $("[data-media-list]");
    target.replaceChildren();
    if (!activeMediaProduct) {
      target.append(node("p", "Select a product to manage its images.", "portal-notice"));
      return;
    }
    try {
      const items = await apiGet(endpoint(`products/${activeMediaProduct.id}/media/`));
      if (!items.length) target.append(node("p", "No images have been uploaded for this product.", "portal-notice"));
      for (const item of items) {
        const card = node("div", undefined, "portal-media-card");
        const image = document.createElement("img");
        image.src = item.url;
        image.alt = item.alt_text || activeMediaProduct.name;
        const remove = node("button", "Remove image", "portal-text-link");
        remove.type = "button";
        remove.addEventListener("click", async () => {
          if (!window.confirm("Remove this image?")) return;
          try {
            await apiDelete(endpoint(`products/${activeMediaProduct.id}/media/${item.id}/`));
            await loadMedia();
          } catch (error) {
            setMessage("[data-media-message]", error.message || "Image could not be removed.");
          }
        });
        card.append(image, node("small", item.is_primary ? "Primary image" : "Product image"), remove);
        target.append(card);
      }
    } catch (error) {
      setMessage("[data-media-message]", error.message || "Images could not be loaded.");
    }
  };

  const loadPromotions = async () => {
    const target = $("[data-promotion-list]");
    target.replaceChildren();
    try {
      const items = await apiGet(endpoint("promotions/"));
      promotions = items.filter((promotion) => promotion.promotion_type === "PRODUCT");
      const productPromotionSelect = $("[data-product-promotions]");
      if (productPromotionSelect) {
        const selected = new Set([...productPromotionSelect.selectedOptions].map((option) => option.value));
        productPromotionSelect.replaceChildren();
        for (const promotion of promotions) {
          const option = new Option(`${promotion.name} · ${promotion.status}`, promotion.id);
          option.selected = selected.has(promotion.id);
          productPromotionSelect.add(option);
        }
      }
      if (!items.length) target.append(node("p", "No promotions have been created yet.", "portal-notice"));
      for (const promotion of items) {
        const row = node("div", undefined, "portal-product-row");
        const details = node("div", undefined, "portal-product-row__details");
        details.append(node("strong", promotion.name), node("small", `${promotion.discount_type} ${promotion.discount_value} · ${promotion.status}`));
        const edit = node("button", "Edit", "portal-button portal-button--quiet");
        edit.type = "button";
        edit.addEventListener("click", () => {
          editingPromotionId = promotion.id;
          const form = $("[data-promotion-form]");
          for (const field of ["name", "promotion_type", "discount_type", "discount_value", "starts_at", "ends_at"]) {
            const value = promotion[field];
            form.elements.namedItem(field).value = ["starts_at", "ends_at"].includes(field) && value ? new Date(value).toISOString().slice(0, 16) : value ?? "";
          }
          form.querySelector("[type=submit]").textContent = "Save promotion";
          form.scrollIntoView({ behavior: "smooth", block: "center" });
        });
        const toggle = node("button", promotion.status === "ACTIVE" ? "Pause" : "Activate", "portal-button portal-button--quiet");
        toggle.type = "button";
        toggle.disabled = ["CANCELLED", "EXPIRED"].includes(promotion.status);
        toggle.addEventListener("click", async () => {
          try {
            const action = promotion.status === "ACTIVE" ? "pause" : "activate";
            await apiPost(endpoint(`promotions/${promotion.id}/${action}/`), {});
            await loadPromotions();
          } catch (error) { setMessage("[data-promotion-message]", error.message || "Promotion status could not be changed."); }
        });
        row.append(details, edit, toggle);
        target.append(row);
      }
    } catch (error) {
      setMessage("[data-promotion-message]", error.message || "Promotions could not be loaded.");
    }
  };

  const publication = async (product, action) => {
    try {
      await apiPost(endpoint(`products/${product.id}/${action}/`), {});
      await loadProducts();
    } catch (error) {
      setMessage("[data-products-message]", error.message || "Publication update failed.");
    }
  };

  const archive = async (product) => {
    if (!window.confirm(`Archive “${product.name}”? This will remove it from the active catalogue.`)) return;
    try {
      await apiPost(endpoint(`products/${product.id}/archive/`), {});
      await loadProducts();
    } catch (error) {
      setMessage("[data-products-message]", error.message || "Product could not be archived.");
    }
  };

  const loadInventoryVariantOptions = async () => {
    const picker = $("[data-inventory-variant-picker]");
    picker.replaceChildren(new Option("Main product stock", ""));
    activeInventoryVariantId = null;
    if (!activeInventoryProduct || activeInventoryProduct.product_type !== "VARIABLE") {
      picker.disabled = true;
      return;
    }
    try {
      const variants = await apiGet(endpoint("products/" + activeInventoryProduct.id + "/variants/"));
      picker.disabled = false;
      for (const variant of variants) picker.add(new Option(variant.name || variant.sku, variant.id));
    } catch (error) {
      picker.disabled = true;
      setMessage("[data-inventory-message]", error.message || "Variants could not be loaded.");
    }
  };
  const loadInventory = async () => {
    try {
      inventoryItems = await apiGet(endpoint("inventory/"));
      const item = inventoryItems.find((row) => row.product_id === activeInventoryProduct?.id && (row.variant_id || null) === activeInventoryVariantId);
      const inventoryList = $("[data-inventory-list]");
      if (inventoryList) {
        inventoryList.replaceChildren();
        if (!inventoryItems.length) inventoryList.append(node("p", "No inventory records yet. Select a product and set its opening stock.", "portal-notice"));
        for (const stock of inventoryItems) {
          const row = node("div", undefined, "portal-product-row");
          row.append(node("strong", (stock.product_name || "Product") + (stock.variant_name ? " · " + stock.variant_name : "")), node("small", stock.quantity_on_hand + " on hand · " + stock.quantity_reserved + " reserved · " + stock.quantity_available + " available"));
          inventoryList.append(row);
        }
      }
      const form = $("[data-inventory-form]");
      const submit = form.querySelector("[type='submit']");
      const quantity = form.elements.namedItem("quantity_on_hand");
      const reason = form.elements.namedItem("reason");
      if (item) {
        quantity.value = "";
        quantity.placeholder = "Enter adjustment (+/-)";
        quantity.min = "";
        quantity.step = "1";
        reason.value = "Stock adjustment";
        submit.textContent = "Adjust stock";
        setMessage("[data-inventory-message]", `Current stock: ${item.quantity_on_hand} on hand · ${item.quantity_reserved} reserved · ${item.quantity_available} available.`);
      } else {
        quantity.value = "";
        quantity.placeholder = "Initial quantity";
        quantity.min = "0";
        reason.value = "Initial stock";
        submit.textContent = "Set initial stock";
        setMessage("[data-inventory-message]", "No stock record exists for this product yet.");
      }
    } catch (error) {
      setMessage("[data-inventory-message]", error.message || "Inventory could not be loaded.");
    }
  };

  const loadProducts = async () => {
    products = await listBusinessProducts(businessId);
    renderProducts();
    fillProductPickers();
    setMessage("[data-products-message]", `${products.length} product${products.length === 1 ? "" : "s"} in this workspace.`);
  };

  const load = async () => {
    if (!sessionStorage.getItem("access_token")) return login();
    try {
      const [user, productRows] = await Promise.all([
        apiGet("/auth/me/"),
        listBusinessProducts(businessId),
      ]);
      const business = (user.businesses || []).find((item) => String(item.id) === String(businessId));
      if (!business) {
        window.location.assign(user.destination || "/access/");
        return;
      }
      access = {
        business,
        permissions: Object.fromEntries((business.capabilities || []).map((code) => [code, true])),
      };
      try {
        access = await apiGet(endpoint("dashboard/"));
      } catch (error) {
        if (error.status === 401) return login();
      }
      products = productRows;
      $("[data-toggle-product-form]").hidden = access.permissions?.["product.create"] !== true;
      renderProducts();
      fillProductPickers();
      await loadInventoryVariantOptions();
      await Promise.all([loadCategories(), loadAttributes(), loadPromotions(), loadInventory()]);
      const initialSection = window.location.hash.slice(1);
      const allowedSections = ["products", "categories", "variants", "attributes", "media", "inventory", "promotions"];
      activateSection(allowedSections.includes(initialSection) ? initialSection : "products");
      if (initialSection === "variants") await loadVariants();
      if (initialSection === "media") await loadMedia();
    } catch (error) {
      if (error.status === 401) login();
      else if (error.status === 403 || error.status === 404) {
        window.location.assign(`/businesses/${businessId}/manage/`);
      } else {
        setMessage("[data-products-message]", error.message || "Catalogue could not be loaded.");
      }
    }
  };

  $("[data-product-search]").addEventListener("input", renderProducts);
  $("[data-product-status-filter]").addEventListener("change", renderProducts);

  $("[data-toggle-product-form]").addEventListener("click", openProductForm);
  $("[data-cancel-product]").addEventListener("click", closeProductForm);

  $("[data-product-form]").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const button = $("[data-save-product]");
    const data = new FormData(formElement);
    const payload = {
      name: String(data.get("name") || "").trim(),
      slug: String(data.get("slug") || "").trim(),
      base_price: String(data.get("base_price") || ""),
      currency: "RWF",
      brand: String(data.get("brand") || "").trim(),
      product_type: data.get("product_type"),
      visibility: data.get("visibility"),
      short_description: String(data.get("short_description") || "").trim(),
      description: String(data.get("description") || "").trim(),
      seo_title: String(data.get("seo_title") || "").trim(),
      seo_description: String(data.get("seo_description") || "").trim(),
      category_ids: [...$("[data-product-categories]").selectedOptions].map((option) => option.value),
      attribute_ids: [...$("[data-product-attributes]").selectedOptions].map((option) => option.value),
      promotion_ids: [...$("[data-product-promotions]").selectedOptions].map((option) => option.value),
    };
    button.disabled = true;
    button.textContent = "Saving…";
    setMessage("[data-product-form-message]", "");
    try {
      if (editingId) await updateProduct(businessId, editingId, payload);
      else await createProduct(businessId, payload);
      closeProductForm();
      await loadProducts();
    } catch (error) {
      setMessage("[data-product-form-message]", error.message || "Product could not be saved.");
    } finally {
      button.disabled = false;
      button.textContent = editingId ? "Save changes" : "Save product";
    }
  });

  $("[data-variant-product-picker]").addEventListener("change", async (event) => {
    activeVariantProduct = products.find((product) => product.id === event.target.value) || null;
    await loadVariants();
  });

  $("[data-variant-form]").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const data = new FormData(formElement);
    if (!activeVariantProduct) {
      setMessage("[data-variant-message]", "Select a variable product first.");
      return;
    }
    try {
      const payload = {
        name: String(data.get("name") || "").trim(),
        barcode: data.get("barcode") || "",
        price_adjustment: data.get("price_adjustment") || "0",
        explicit_price: data.get("explicit_price") || null,
        attribute_value_ids: [...$("[data-variant-attributes]").selectedOptions].map((option) => option.value),
      };
      if (editingVariantId) {
        await apiPatch(endpoint("products/" + activeVariantProduct.id + "/variants/" + editingVariantId + "/"), payload);
        editingVariantId = null;
        $("[data-save-variant]").textContent = "Add variant";
        setMessage("[data-variant-message]", "Variant updated successfully.");
      } else {
        await apiPost(endpoint("products/" + activeVariantProduct.id + "/variants/"), payload);
        setMessage("[data-variant-message]", "Variant created. Its SKU was generated automatically.");
      }
      resetForm(formElement);
      await loadVariants();
    } catch (error) {
      setMessage("[data-variant-message]", error.message || "Variant could not be created.");
    }
  });

  $("[data-create-inline-attribute]").addEventListener("click", async () => {
    const name = $("[name=inline_attribute_name]").value.trim();
    const dataType = $("[name=inline_attribute_type]").value;
    if (!name) { setMessage("[data-inline-attribute-message]", "Enter an attribute name."); return; }
    try {
      const created = await apiPost(endpoint("attributes/"), { name, data_type: dataType, is_variant_attribute: true });
      await loadAttributes();
      const option = [...$("[data-product-attributes]").options].find((item) => item.value === created.id);
      if (option) option.selected = true;
      $("[name=inline_attribute_name]").value = "";
      setMessage("[data-inline-attribute-message]", created.name + " was saved and selected for this product.");
    } catch (error) { setMessage("[data-inline-attribute-message]", error.message || "Attribute could not be created."); }
  });
  $("[data-attribute-form]").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const data = new FormData(formElement);
    try {
      await apiPost(endpoint("attributes/"), {
        name: data.get("name"),
        data_type: data.get("data_type"),
        is_variant_attribute: data.get("is_variant_attribute") === "on",
      });
      resetForm(formElement);
      setMessage("[data-attribute-message]", "Attribute created.");
      await loadAttributes();
    } catch (error) {
      setMessage("[data-attribute-message]", error.message || "Attribute could not be created.");
    }
  });

  $("[data-attribute-value-form]").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const data = new FormData(formElement);
    try {
      await apiPost(endpoint(`attributes/${data.get("attribute_id")}/values/`), {
        value: data.get("value"),
        display_label: data.get("value"),
      });
      resetForm(formElement);
      setMessage("[data-attribute-value-message]", "Attribute value added.");
      await loadAttributes();
    } catch (error) {
      setMessage("[data-attribute-value-message]", error.message || "Attribute value could not be added.");
    }
  });

  $("[data-media-product-picker]").addEventListener("change", async (event) => {
    activeMediaProduct = products.find((product) => product.id === event.target.value) || null;
    await loadMedia();
  });

  let imagePreviewUrl = null;
  $("[name=file]").addEventListener("change", (event) => {
    const preview = $("[data-image-preview]");
    const file = event.target.files?.[0];
    if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
    imagePreviewUrl = null;
    preview.replaceChildren();
    preview.hidden = !file;
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setMessage("[data-media-message]", "Choose a supported image file.");
      event.target.value = "";
      preview.hidden = true;
      return;
    }
    imagePreviewUrl = URL.createObjectURL(file);
    const image = document.createElement("img");
    image.src = imagePreviewUrl;
    image.alt = "Selected product image preview";
    preview.append(image, node("span", file.name));
    setMessage("[data-media-message]", "Image ready to upload.");
  });
  $("[data-media-form]").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    if (!activeMediaProduct) {
      setMessage("[data-media-message]", "Select a product first.");
      return;
    }
    try {
      await apiPost(endpoint(`products/${activeMediaProduct.id}/media/upload/`), new FormData(formElement));
      resetForm(formElement);
      setMessage("[data-media-message]", "Image uploaded successfully.");
      await loadMedia();
      await loadProducts();
    } catch (error) {
      setMessage("[data-media-message]", error.message || "Image upload failed.");
    }
  });

  $("[data-inventory-product-picker]").addEventListener("change", async (event) => {
    activeInventoryProduct = products.find((product) => product.id === event.target.value) || null;
    await loadInventoryVariantOptions();
    await loadInventory();
  });

  $("[data-inventory-variant-picker]").addEventListener("change", async (event) => {
    activeInventoryVariantId = event.target.value || null;
    await loadInventory();
  });

  $("[data-inventory-form]").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const data = new FormData(formElement);
    if (!activeInventoryProduct) {
      setMessage("[data-inventory-message]", "Select a product first.");
      return;
    }
    try {
      const existing = inventoryItems.find((row) => row.product_id === activeInventoryProduct.id && !row.variant_id);
      if (existing) {
        const delta = Number(data.get("quantity_on_hand"));
        if (!Number.isInteger(delta) || delta === 0) {
          setMessage("[data-inventory-message]", "Enter a non-zero whole-number adjustment. Use a negative value to remove stock.");
          return;
        }
        await apiPost(endpoint("inventory/adjust/"), {
          inventory_item_id: existing.id,
          quantity_delta: delta,
          reason: data.get("reason"),
        });
      } else {
        const quantity = Number(data.get("quantity_on_hand"));
        if (!Number.isInteger(quantity) || quantity < 0) {
          setMessage("[data-inventory-message]", "Enter a valid non-negative whole-number opening quantity.");
          return;
        }
        await apiPost(endpoint("inventory/initialize/"), {
          product_id: activeInventoryProduct.id,
          variant_id: activeInventoryVariantId,
          quantity_on_hand: quantity,
          reason: data.get("reason"),
        });
      }
      resetForm(formElement);
      await loadInventory();
      setMessage("[data-inventory-message]", "Inventory saved successfully.");
    } catch (error) {
      setMessage("[data-inventory-message]", error.message || "Stock could not be saved. Existing stock must be adjusted, not re-initialised.");
    }
  });

  $("[data-promotion-form]").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const data = new FormData(formElement);
    const startsAt = new Date(data.get("starts_at"));
    const endsAt = new Date(data.get("ends_at"));
    if (Number.isNaN(startsAt.getTime()) || Number.isNaN(endsAt.getTime()) || startsAt >= endsAt) {
      setMessage("[data-promotion-message]", "Choose a valid start and end time. The end must be after the start.");
      return;
    }
    try {
      const payload = {
        name: data.get("name"),
        promotion_type: data.get("promotion_type"),
        discount_type: data.get("discount_type"),
        discount_value: data.get("discount_value"),
        starts_at: startsAt.toISOString(),
        ends_at: endsAt.toISOString(),
      };
      if (editingPromotionId) {
        await apiPatch(endpoint("promotions/" + editingPromotionId + "/"), payload);
        editingPromotionId = null;
        formElement.querySelector("[type=submit]").textContent = "Create promotion";
        setMessage("[data-promotion-message]", "Promotion updated successfully.");
      } else {
        await apiPost(endpoint("promotions/"), payload);
        setMessage("[data-promotion-message]", "Promotion created as a draft.");
      }
      resetForm(formElement);
      setMessage("[data-promotion-message]", "Promotion created as a draft.");
      await loadPromotions();
    } catch (error) {
      setMessage("[data-promotion-message]", error.message || "Promotion could not be created.");
    }
  });

  $("[data-logout]").addEventListener("click", () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");
    sessionStorage.removeItem("user");
    window.location.assign("/login/");
  });

  load();
}
