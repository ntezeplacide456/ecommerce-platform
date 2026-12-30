import { listBusinessProducts } from "../api/catalog.api.js";
import { createProductCard } from "../components/product-card.js";
import { renderSkeletons } from "../components/skeleton.js";
import { renderEmptyState } from "../components/empty-state.js";
import { renderErrorState } from "../components/error-state.js";
import { el } from "../core/dom.js";

const root = document.querySelector("[data-business-id]");
const businessId = root?.dataset.businessId;
const header = document.querySelector("[data-business-header]");
const grid = document.querySelector("[data-product-grid]");

let controller = null;
async function load(page = 1) {
  controller?.abort();
  controller = new AbortController();
  renderSkeletons(grid, 8);
  try {
    const data = await listBusinessProducts(businessId, { page, signal: controller.signal });
    // Response is expected as {business, products} OR {results: [...]}.
    const products = data.products || data.results || (Array.isArray(data) ? data : []);
    const business = data.business;

    if (business && header) {
      header.replaceChildren(
        el("h1", { class: "h1", text: business.name || "Business" }),
        business.description ? el("p", { text: business.description }) : null,
      );
    }

    grid.replaceChildren();
    if (!products.length) {
      renderEmptyState(grid, { title: "No products yet", message: "This business hasn't listed products." });
      return;
    }
    const frag = document.createDocumentFragment();
    for (const p of products) frag.appendChild(createProductCard(p));
    grid.appendChild(frag);
  } catch (err) {
    if (err.name === "AbortError") return;
    renderErrorState(grid, { message: "Could not load storefront.", onRetry: () => load(page) });
  }
}
if (businessId) load(1);