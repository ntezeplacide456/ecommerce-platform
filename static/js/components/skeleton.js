export function renderSkeletons(container, count = 8) {
  container.replaceChildren();
  const frag = document.createDocumentFragment();
  for (let i = 0; i < count; i++) {
    const card = document.createElement("div");
    card.className = "product-card product-card--skeleton";
    // Static skeleton markup (no API data) — safe.
    card.innerHTML = `
      <div class="skeleton skeleton--image"></div>
      <div class="product-card__body">
        <div class="skeleton skeleton--text"></div>
        <div class="skeleton skeleton--title"></div>
        <div class="skeleton skeleton--price"></div>
      </div>`;
    frag.appendChild(card);
  }
  container.appendChild(frag);
}