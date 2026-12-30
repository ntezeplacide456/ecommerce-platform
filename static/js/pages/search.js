import { listProducts } from "../api/catalog.api.js";
import { createProductCard } from "../components/product-card.js";
import { renderSkeletons } from "../components/skeleton.js";
import { renderEmptyState } from "../components/empty-state.js";
import { renderErrorState } from "../components/error-state.js";

const grid = document.querySelector("[data-product-grid]");
const heading = document.querySelector("[data-search-query]");
const pagination = document.querySelector("[data-pagination]");

const q = new URLSearchParams(location.search).get("q") || "";
if (heading) heading.textContent = q ? `Results for “${q}”` : "Search Gura Go";

let controller = null;
async function load(page = 1) {
  controller?.abort();
  controller = new AbortController();
  renderSkeletons(grid, 8);
  try {
    const data = await listProducts({ q: q || undefined, page, signal: controller.signal });
    const products = data.results || [];
    grid.replaceChildren();
    if (!products.length) {
      renderEmptyState(grid, {
        title: q ? `No results for “${q}”` : "Start typing to search",
        message: q ? "Try a different search." : "",
      });
      return;
    }
    const frag = document.createDocumentFragment();
    for (const p of products) frag.appendChild(createProductCard(p));
    grid.appendChild(frag);
  } catch (err) {
    if (err.name === "AbortError") return;
    renderErrorState(grid, { message: "Search failed.", onRetry: () => load(page) });
  }
}
load(1);