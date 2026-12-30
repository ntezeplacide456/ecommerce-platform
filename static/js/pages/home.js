import { listProducts, listCategories } from "../api/catalog.api.js";
import { createProductCard } from "../components/product-card.js";
import { renderSkeletons } from "../components/skeleton.js";
import { renderEmptyState } from "../components/empty-state.js";
import { renderErrorState } from "../components/error-state.js";
import { el } from "../core/dom.js";

const productsGrid = document.querySelector("[data-home-products]");
const categoriesGrid = document.querySelector("[data-home-categories]");

async function loadProducts() {
  renderSkeletons(productsGrid, 8);
  try {
    const data = await listProducts({ ordering: "-published_at", page: 1 });
    const products = data.results || [];
    productsGrid.replaceChildren();
    if (!products.length) {
      renderEmptyState(productsGrid, { title: "No products yet", message: "Check back soon." });
      return;
    }
    const frag = document.createDocumentFragment();
    for (const p of products) frag.appendChild(createProductCard(p));
    productsGrid.appendChild(frag);
  } catch {
    renderErrorState(productsGrid, { message: "Could not load products.", onRetry: loadProducts });
  }
}

async function loadCategories() {
  try {
    const cats = await listCategories();
    categoriesGrid.replaceChildren();
    for (const cat of (Array.isArray(cats) ? cats : []).slice(0, 8)) {
      const card = el("a", {
        class: "category-card",
        href: `/catalog/?category_ids=${encodeURIComponent(cat.id)}`,
      }, [el("span", { class: "category-card__name", text: cat.name })]);
      categoriesGrid.appendChild(card);
    }
  } catch { /* non-fatal */ }
}

loadProducts();
if (categoriesGrid) loadCategories();