import { listBusinessOrders } from "../api/commerce.api.js";

const root = document.querySelector("[data-business-orders]");
if (root) {
  const businessId = root.dataset.businessId;
  const list = root.querySelector("[data-order-list]");

  const el = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };

  async function loadOrders() {
    try {
      const orders = await listBusinessOrders(businessId);
      const counts = {
        total: orders.length,
        pending: orders.filter((order) => order.status === "PENDING_PAYMENT").length,
        processing: orders.filter((order) => ["CONFIRMED", "PROCESSING"].includes(order.status)).length,
        completed: orders.filter((order) => order.status === "COMPLETED").length,
      };
      root.querySelector("[data-order-total]").textContent = counts.total;
      root.querySelector("[data-order-pending]").textContent = counts.pending;
      root.querySelector("[data-order-processing]").textContent = counts.processing;
      root.querySelector("[data-order-completed]").textContent = counts.completed;
      list.replaceChildren();
      if (!orders.length) {
        list.append(el("p", "No customer orders have been received yet.", "portal-notice"));
        return;
      }
      for (const order of orders) {
        const row = el("article", undefined, "business-data-row");
        const details = el("div", undefined, "business-data-row__main");
        details.append(el("strong", order.number || "Order"));
        details.append(el("small", `${order.customer_name || "Customer"} · ${new Date(order.created_at).toLocaleDateString("en-RW")}`));
        const amount = el("strong", `${order.currency || "RWF"} ${new Intl.NumberFormat("en-RW", { maximumFractionDigits: 0 }).format(Number(order.grand_total || 0))}`, "business-data-row__value");
        const status = el("span", String(order.status || "PENDING_PAYMENT").toLowerCase().replaceAll("_", " "), "business-data-row__status");
        row.append(details, amount, status);
        list.append(row);
      }
    } catch (error) {
      if (error.status === 401) {
        window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
        return;
      }
      list.replaceChildren(el("p", error.message || "Orders could not be loaded.", "portal-notice"));
      const feedback = root.querySelector("[data-portal-error]");
      if (feedback) feedback.textContent = error.message || "Orders could not be loaded.";
    }
  }

  loadOrders();
}
