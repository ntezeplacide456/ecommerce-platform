// empty-state.js
export function renderEmptyState(container, { title = "No results", message = "" } = {}) {
  container.replaceChildren();
  const div = document.createElement("div");
  div.className = "empty-state";
  const h = document.createElement("h3");
  h.className = "empty-state__title";
  h.textContent = title;
  const p = document.createElement("p");
  p.className = "empty-state__message";
  p.textContent = message;
  div.append(h, p);
  container.appendChild(div);
}