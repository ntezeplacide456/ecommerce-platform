import { getProduct } from "../api/catalog.api.js";
import { apiPost } from "../api/client.js";
import { formatMoney } from "../utils/format.js";
import { el } from "../core/dom.js";
import { renderErrorState } from "../components/error-state.js";

const root = document.querySelector("[data-product-detail]");
const productId = root?.dataset.productId;
const skeleton = document.querySelector("[data-skeleton]");
const content = document.querySelector("[data-product-content]");

function renderProduct(p) {
  const images = (p.images?.length ? p.images : [{ url: p.primary_image, alt_text: p.name }]).filter((i) => i?.url);
  const main = images[0]?.url || "";
  const gallery = el("div", { class: "product-detail__media" }, [
    el("img", { src: main, alt: images[0]?.alt_text || p.name || "", width: 720, height: 900 }),
  ]);

  const hasPromo = p.promo_price != null;
  const priceRow = el("div", { class: "product-detail__price" }, [
    el("span", { class: "price", text: formatMoney(p.effective_price ?? p.base_price, p.currency) }),
    hasPromo ? el("span", { class: "price__compare", text: formatMoney(p.base_price, p.currency) }) : null,
  ]);

  const variants = (p.variants || []).filter((v) => v.is_active !== false);
  const variantList = el("div", { class: "variant-list" },
    variants.length
      ? variants.map((v) => el("div", { class: "variant-item" }, [
          el("div", {}, [
            el("strong", { text: v.sku || v.id }),
            el("div", { text: (v.attributes || []).map((a) => a.value).join(" · ") || "Standard" }),
          ]),
          el("div", {}, [
            el("div", { text: formatMoney(v.effective_price, p.currency) }),
            el("small", { text: v.in_stock ? `In stock (${v.stock_quantity})` : "Out of stock" }),
          ]),
        ]))
      : [el("p", { text: "Standard product" })]
  );

  const available = p.availability !== "OUT_OF_STOCK" && p.in_stock !== false;
  const quantity = el("input", {
    class: "input product-detail__quantity",
    attrs: { type: "number", min: "1", max: "99", value: "1", inputmode: "numeric", "aria-label": "Quantity" },
  });
  const addButton = el("button", {
    class: "btn btn--primary btn--lg",
    text: available ? "Add to cart" : "Out of stock",
    type: "button", disabled: !available || !p.business_id,
  });
  const feedback = el("p", {
    class: "product-detail__feedback",
    attrs: { role: "status", "aria-live": "polite" },
  });
  addButton.addEventListener("click", async () => {
    if (!sessionStorage.getItem("access_token")) {
      window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
      return;
    }
    const count = Number(quantity.value);
    if (!Number.isInteger(count) || count < 1 || count > 99) {
      feedback.dataset.state = "error";
      feedback.textContent = "Enter a quantity between 1 and 99.";
      return;
    }
    addButton.disabled = true;
    addButton.textContent = "Adding…";
    feedback.textContent = "";
    try {
      await apiPost(`/businesses/${encodeURIComponent(p.business_id)}/cart/`, {
        product_id: p.id,
        quantity: count,
      });
      feedback.dataset.state = "success";
      feedback.textContent = "Added to your cart.";
      addButton.textContent = "Added to cart";
    } catch (error) {
      feedback.dataset.state = "error";
      feedback.textContent = error.message || "Could not add this item. Please try again.";
      addButton.textContent = "Add to cart";
    } finally {
      addButton.disabled = false;
    }
  });

  const purchase = el("div", { class: "product-detail__purchase" }, [
    el("label", { class: "stack product-detail__quantity-label" }, [
      el("span", { text: "Quantity" }),
      quantity,
    ]),
    addButton,
  ]);
  const info = el("div", { class: "product-detail__info stack" }, [
    el("a", {
      class: "product-detail__business",
      href: `/businesses/${encodeURIComponent(p.business_id)}/`,
      text: p.business_name || "Gura Go seller",
    }),
    el("h1", { class: "h1", text: p.name || "Untitled product" }),
    priceRow,
    el("p", { text: p.description || p.short_description || " " }),
    purchase,
    feedback,
    el("h2", { class: "h3", text: `Available options (${variants.length})` }),
    variantList,
  ]);

  content.replaceChildren(el("div", { class: "product-detail" }, [gallery, info]));
  document.querySelector("[data-product-seo-fallback]")?.remove();
  content.hidden = false;
}

async function init() {
  if (!productId) return;
  try {
    const p = await getProduct(productId);
    renderProduct(p);
    if (skeleton) skeleton.hidden = true;
  } catch (err) {
    if (skeleton) skeleton.hidden = true;
    renderErrorState(root, {
      message: err.status === 404 ? "Product not found." : "Could not load product.",
      onRetry: init,
    });
  }
}
init();
