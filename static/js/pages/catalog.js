import { listProducts, listCategories } from "../api/catalog.api.js";
import { createProductCard } from "../components/product-card.js";
import { renderSkeletons } from "../components/skeleton.js";
import { renderEmptyState } from "../components/empty-state.js";
import { renderErrorState } from "../components/error-state.js";

const grid = document.querySelector("[data-product-grid]");
const countEl = document.querySelector("[data-result-count]");
const paginationEl = document.querySelector("[data-pagination]");
const sortEl = document.querySelector("[data-sort]");
const searchEl = document.querySelector("[data-search]");
const categoryEl = document.querySelector("[data-category]");
const resetEl = document.querySelector("[data-reset]");

const params = new URLSearchParams(location.search);
const state = {
  q: params.get("q") || "",
  category_ids: params.get("category_ids") || "",
  ordering: params.get("ordering") || "-published_at",
  page: Number(params.get("page") || 1),
};
let controller = null;

async function load(page = state.page) {
  state.page = page;
  controller?.abort();
  controller = new AbortController();

  renderSkeletons(grid, 8);
  countEl.textContent = "Loading…";

  try {
    const data = await listProducts({
      page,
      q: state.q || undefined,
      category_ids: state.category_ids || undefined,
      ordering: state.ordering || undefined,
      signal: controller.signal,
    });

    const products = data.results || [];
    grid.replaceChildren();
    if (!products.length) {
      renderEmptyState(grid, {
        title: "No products found",
        message: state.q || state.category_ids ? "Try adjusting your filters." : "Check back soon.",
      });
      countEl.textContent = "0 products";
      paginationEl.replaceChildren();
      return;
    }
    const frag = document.createDocumentFragment();
    for (const p of products) frag.appendChild(createProductCard(p));
    grid.appendChild(frag);

    countEl.textContent = `${data.count} product${data.count === 1 ? "" : "s"}`;
    renderPagination(data, page);
  } catch (err) {
    if (err.name === "AbortError") return;
    renderErrorState(grid, {
      message: "Could not load products. Please try again.",
      onRetry: () => load(page),
    });
    countEl.textContent = "";
  }
}

function renderPagination(data, currentPage) {
  paginationEl.replaceChildren();
  if (!data.next && !data.previous) return;
  const wrap = document.createElement("div");
  wrap.className = "pagination";
  if (data.previous) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn btn--ghost btn--sm";
    b.textContent = "Previous";
    b.addEventListener("click", () => load(currentPage - 1));
    wrap.appendChild(b);
  }
  if (data.next) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn btn--ghost btn--sm";
    b.textContent = "Next";
    b.addEventListener("click", () => load(currentPage + 1));
    wrap.appendChild(b);
  }
  paginationEl.appendChild(wrap);
}

function syncUrl() {
  const p = new URLSearchParams();
  if (state.q) p.set("q", state.q);
  if (state.category_ids) p.set("category_ids", state.category_ids);
  if (state.ordering && state.ordering !== "-published_at") p.set("ordering", state.ordering);
  if (state.page > 1) p.set("page", String(state.page));
  const qs = p.toString();
  history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
}

async function loadCategories() {
  if (!categoryEl) return;
  try {
    const cats = await listCategories();
    for (const cat of Array.isArray(cats) ? cats : []) {
      const opt = document.createElement("option");
      opt.value = cat.id;
      opt.textContent = cat.name;
      categoryEl.appendChild(opt);
    }
    if (state.category_ids) categoryEl.value = state.category_ids;
  } catch {
    // non-fatal — filter just stays empty
  }
}

let debounceTimer;
searchEl?.addEventListener("input", (e) => {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => {
    state.q = e.target.value.trim();
    state.page = 1;
    syncUrl();
    load(1);
  }, 300);
});
categoryEl?.addEventListener("change", (e) => {
  state.category_ids = e.target.value;
  state.page = 1;
  syncUrl();
  load(1);
});
sortEl?.addEventListener("change", (e) => {
  state.ordering = e.target.value || "-published_at";
  state.page = 1;
  syncUrl();
  load(1);
});
resetEl?.addEventListener("click", () => {
  state.q = ""; state.category_ids = ""; state.ordering = "-published_at"; state.page = 1;
  if (searchEl) searchEl.value = "";
  if (categoryEl) categoryEl.value = "";
  if (sortEl) sortEl.value = "-published_at";
  syncUrl();
  load(1);
});

if (searchEl) searchEl.value = state.q;
if (sortEl) sortEl.value = state.ordering;

loadCategories();
load(1);