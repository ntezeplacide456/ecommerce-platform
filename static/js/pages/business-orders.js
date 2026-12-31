import { apiGet } from "../api/client.js";
import { listBusinessOrders } from "../api/commerce.api.js";

const root = document.querySelector("[data-business-orders]");
if (root) {
  const businessId = root.dataset.businessId;
  const message = root.querySelector("[data-orders-message]");
  const list = root.querySelector("[data-orders-list]");

  const login = () => window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
  const node = (tag, text, className) => {
    const item = document.createElement(tag);
    if (text !== undefined) item.textContent = text;
    if (className) item.className = className;
    return item;
  };
  const money = (amount, currency) =>
    `${currency || "RWF"} ${new Intl.NumberFormat("en-RW", { maximumFractionDigits: 0 }).format(Number(amount || 0))}`;

  const render = (orders) => {
    list.replaceChildren();
    if (!orders.length) {
      const empty = node("div", undefined, "portal-empty");
      empty.append(node("div", "▤", "portal-empty__icon"));
      empty.append(node("h2", "No orders yet"));
      empty.append(node("p", "Customer orders placed with this business will appear here."));
      list.append(empty);
      return;
    }

    for (const order of orders) {
      const card = node("article", undefined, "portal-order-row");
      const top = node("div", undefined, "portal-order-row__top");
      const identity = node("div");
      identity.append(node("strong", order.number));
      identity.append(node("small", order.customer_name || order.customer_email));
      const state = node("span", String(order.status || "").toLowerCase().replaceAll("_", " "), "portal-business-card__status");
      top.append(identity, state);

      const meta = node("div", undefined, "portal-order-row__meta");
      meta.append(node("span", `Placed ${new Date(order.created_at).toLocaleDateString()}`));
      meta.append(node("span", `${order.items?.length || 0} item(s)`));
      meta.append(node("strong", money(order.grand_total, order.currency)));

      const payment = node("span", `Payment: ${String(order.payment_status || "NOT_SUBMITTED").toLowerCase().replaceAll("_", " ")}`, "portal-order-row__payment");
      card.append(top, meta, payment);
      if (order.shipping_address?.address_line1) {
        card.append(node(
          "small",
          `Delivery: ${[order.shipping_address.address_line1, order.shipping_address.city].filter(Boolean).join(", ")}`,
          "portal-order-row__address",
        ));
      }
      list.append(card);
    }
  };

  root.querySelector("[data-logout]")?.addEventListener("click", () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");
    sessionStorage.removeItem("user");
    window.location.assign("/login/");
  });

  if (!sessionStorage.getItem("access_token")) {
    login();
  } else {
    Promise.all([
      apiGet(`/businesses/${encodeURIComponent(businessId)}/dashboard/`),
      listBusinessOrders(businessId),
    ])
      .then(([dashboard, orders]) => {
        if (dashboard.permissions?.["order.view"] !== true) {
          window.location.assign(`/businesses/${encodeURIComponent(businessId)}/manage/`);
          return;
        }
        render(Array.isArray(orders) ? orders : []);
        if (message) message.textContent = `${orders.length} order${orders.length === 1 ? "" : "s"}.`;
      })
      .catch((error) => {
        if (error.status === 401) login();
        else if (error.status === 403 || error.status === 404) {
          window.location.assign(`/businesses/${encodeURIComponent(businessId)}/manage/`);
        } else if (message) message.textContent = error.message || "Orders could not be loaded.";
      });
  }
}
