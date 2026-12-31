import { el } from "../core/dom.js";
import { apiPost } from "../api/client.js";
import { formatMoney, getCardImage } from "../utils/format.js";

const AVAILABILITY_LABEL = {
  IN_STOCK: "In stock",
  LOW_STOCK: "Low stock",
  OUT_OF_STOCK: "Out of stock",
};

export function createProductCard(product) {
  const hasPromo = product.promo_price != null;
  const displayPrice = product.effective_price ?? product.base_price;
  const availability = product.availability || (product.in_stock ? "IN_STOCK" : "OUT_OF_STOCK");
  const available = availability !== "OUT_OF_STOCK";

  const img = el("img", {
    src: getCardImage(product),
    alt: product.name || "",
    loading: "lazy",
    width: 400,
    height: 500,
  });

  const media = el("a", {
    class: "product-card__media",
    href: `/products/${encodeURIComponent(product.id)}/`,
    attrs: { "aria-label": `View ${product.name || "product"}` },
  }, [img]);

  const titleLink = el("a", {
    href: `/products/${encodeURIComponent(product.id)}/`,
    text: product.name || "Untitled product",
  });

  const title = el("h3", { class: "product-card__title" }, [titleLink]);
  const business = el("a", {
    class: "product-card__business",
    href: `/businesses/${encodeURIComponent(product.business_id)}/`,
    text: product.business_name || "Gura Go seller",
  });

  const priceWrap = el("div", { class: "product-card__price" });
  priceWrap.append(el("span", { class: "price", text: formatMoney(displayPrice, product.currency) }));
  if (hasPromo) {
    priceWrap.append(el("span", { class: "price__compare", text: formatMoney(product.base_price, product.currency) }));
  }

  const badge = el("span", {
    class: `badge badge--${availability.toLowerCase()}`,
    text: AVAILABILITY_LABEL[availability] || availability,
  });

  const footer = el("div", { class: "product-card__footer" }, [priceWrap, badge]);
  const addButton = el("button", {
    class: "btn btn--primary btn--sm product-card__add",
    text: available ? "Add to cart" : "Unavailable",
    attrs: { type: "button", disabled: !available || !product.business_id },
  });
  const feedback = el("p", { class: "product-card__feedback", attrs: { role: "status", "aria-live": "polite" } });

  addButton.addEventListener("click", async () => {
    if (!sessionStorage.getItem("access_token")) {
      window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname + window.location.search)}`);
      return;
    }
    addButton.disabled = true;
    addButton.textContent = "Adding…";
    feedback.textContent = "";
    try {
      await apiPost(`/businesses/${encodeURIComponent(product.business_id)}/cart/`, {
        product_id: product.id,
        quantity: 1,
      });
      addButton.textContent = "Added";
      feedback.textContent = "Added to your cart.";
    } catch (error) {
      addButton.textContent = "Add to cart";
      feedback.textContent = error.status === 401
        ? "Please sign in to add this item."
        : (error.message || "Could not add this item. Please try again.");
    } finally {
      addButton.disabled = false;
    }
  });

  const body = el("div", { class: "product-card__body" }, [business, title, footer, addButton, feedback]);
  return el("article", { class: "product-card" }, [media, body]);
}
