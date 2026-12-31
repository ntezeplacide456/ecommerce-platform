import { apiGet } from "../api/client.js";

const root = document.querySelector("[data-business-panel]");
if (root) {
  const businessId = root.dataset.businessId;
  const errorNode = root.querySelector("[data-dashboard-error]");
  const toggle = root.querySelector("[data-sidebar-toggle]");
  const formatMoney = (value) => new Intl.NumberFormat("en-RW", { maximumFractionDigits: 0 }).format(Number(value || 0));
  const set = (key, value) => {
    const node = root.querySelector(`[data-stat="${key}"]`);
    if (node) node.textContent = key === "completed_value" ? formatMoney(value) : String(value ?? "0");
  };

  toggle?.addEventListener("click", () => {
    const open = root.classList.toggle("is-sidebar-open");
    toggle.setAttribute("aria-expanded", String(open));
  });
  root.addEventListener("click", (event) => {
    if (root.classList.contains("is-sidebar-open") && event.target.closest(".business-main")) {
      root.classList.remove("is-sidebar-open");
      toggle?.setAttribute("aria-expanded", "false");
    }
  });

  apiGet(`/businesses/${businessId}/dashboard/`)
    .then((data) => {
      for (const [section, values] of Object.entries(data)) {
        if (!values || typeof values !== "object") continue;
        for (const [key, value] of Object.entries(values)) set(`${section}.${key}`, value);
      }
    })
    .catch((error) => {
      if (errorNode) errorNode.textContent = error.message || "Dashboard information could not be loaded. Refresh the page to try again.";
    });
}
