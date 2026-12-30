import { listProducts } from "../api/catalog.api.js";
import { createProductCard } from "../components/product-card.js";
import { renderSkeletons } from "../components/skeleton.js";
import { renderEmptyState } from "../components/empty-state.js";
import { renderErrorState } from "../components/error-state.js";

const root = document.querySelector("[data-category-page]");
const categoryId = root?.dataset.categoryId;
const grid = document.querySelector("[data-product-grid]");
const pagination = document.querySelector("[data-pagination]");

let controller = null;
async function load(page = 1) {
  controller?.abort();
  controller = new AbortController();
  renderSkeletons(grid, 8);
  try {
    const data = await listProducts({ category_ids: categoryId, page, signal: controller.signal });
    const products = data.results || [];
    grid.replaceChildren();
    if (!products.length) {
      renderEmptyState(grid, { title: "No products in this category", message: "" });
      return;
    }
    const frag = document.createDocumentFragment();
    for (const p of products) frag.appendChild(createProductCard(p));
    grid.appendChild(frag);
  } catch (err) {
    if (err.name === "AbortError") return;
    renderErrorState(grid, { message: "Could not load category.", onRetry: () => load(page) });
  }
}
if (categoryId) load(1);