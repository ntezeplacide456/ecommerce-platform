// error-state.js
export function renderErrorState(container, { message = "Something went wrong.", onRetry } = {}) {
  container.replaceChildren();
  const div = document.createElement("div");
  div.className = "error-state";
  const p = document.createElement("p");
  p.className = "error-state__message";
  p.textContent = message;
  div.appendChild(p);
  if (onRetry) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn--ghost";
    btn.textContent = "Try again";
    btn.addEventListener("click", onRetry);
    div.appendChild(btn);
  }
  container.appendChild(div);
}