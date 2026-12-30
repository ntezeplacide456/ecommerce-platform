import { el } from "../core/dom.js";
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

  const business = el("p", { class: "product-card__business", text: product.business_name || "" });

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

  const body = el("div", { class: "product-card__body" }, [business, title, footer]);
  return el("article", { class: "product-card" }, [media, body]);
}