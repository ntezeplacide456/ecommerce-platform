import { getProduct } from "../api/catalog.api.js";
import { formatMoney } from "../utils/format.js";
import { el } from "../core/dom.js";
import { renderErrorState } from "../components/error-state.js";

const root = document.querySelector("[data-product-detail]");
const productId = root?.dataset.productId;
const skeleton = document.querySelector("[data-skeleton]");
const content = document.querySelector("[data-product-content]");

function renderProduct(p) {
  const images = (p.images?.length ? p.images : [{ url: p.primary_image, alt_text: p.name }])
    .filter((i) => i?.url);
  const main = images[0]?.url || "";

  const gallery = el("div", { class: "product-detail__media" }, [
    el("img", { src: main, alt: p.name || "", width: 600, height: 750 }),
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
      : [el("p", { text: "No active variants." })]
  );

  const info = el("div", { class: "product-detail__info stack" }, [
    el("p", { class: "text-muted", text: p.business_name || "" }),
    el("h1", { class: "h1", text: p.name || "Untitled product" }),
    priceRow,
    el("p", { text: p.description || p.short_description || "" }),
    el("h2", { class: "h3", text: `Variants (${variants.length})` }),
    variantList,
  ]);

  content.replaceChildren(el("div", { class: "product-detail" }, [gallery, info]));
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