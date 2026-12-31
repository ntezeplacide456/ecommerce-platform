import { listMyOrders } from "../api/commerce.api.js";

const root = document.querySelector("[data-customer-orders]");
if (root) {
  const list = root.querySelector("[data-order-list]");
  const money = (amount, currency = "RWF") => new Intl.NumberFormat("en-RW", { style: "currency", currency, maximumFractionDigits: 0 }).format(Number(amount || 0));
  const node = (tag, text, cls) => { const el = document.createElement(tag); if (text !== undefined) el.textContent = text; if (cls) el.className = cls; return el; };
  const label = (status) => ({ PENDING_PAYMENT: "Awaiting payment", CONFIRMED: "Confirmed", PROCESSING: "Processing", COMPLETED: "Completed", CANCELLED: "Cancelled" }[status] || status);

  async function load() {
    try {
      const orders = await listMyOrders();
      list.replaceChildren();
      if (!orders.length) {
        const empty = node("div", undefined, "customer-empty");
        empty.append(node("h2", "No orders yet", "h3"), node("p", "When you place an order, its progress will appear here."));
        const link = node("a", "Explore products", "btn btn--primary"); link.href = "/catalog/";
        empty.append(link); list.append(empty); return;
      }
      for (const order of orders) {
        const card = node("article", undefined, "customer-order-card");
        const head = node("header", undefined, "customer-order-card__header");
        const title = node("div");
        title.append(node("span", order.number, "eyebrow"), node("h2", order.business_name || "Business order", "h3"), node("small", new Date(order.created_at).toLocaleDateString()));
        head.append(title, node("span", label(order.status), `customer-status customer-status--${order.status.toLowerCase()}`));
        const summary = node("div", undefined, "customer-order-card__summary");
        summary.append(node("span", `${(order.items || []).length} product line(s) · Payment: ${({ NOT_SUBMITTED: "Not submitted", SUBMITTED: "Awaiting verification", VERIFIED: "Verified", REJECTED: "Rejected" }[order.payment_status] || order.payment_status)}`), node("strong", money(order.grand_total, order.currency)));
        const actions = node("div", undefined, "customer-order-card__actions");
        const track = node("a", "Track order", "btn btn--secondary btn--sm"); track.href = `/account/orders/${encodeURIComponent(order.id)}/`;
        actions.append(track);
        if (order.status === "PENDING_PAYMENT") {
          const pay = node("a", "Payment instructions", "btn btn--primary btn--sm"); pay.href = `/orders/${encodeURIComponent(order.id)}/pay/`; actions.append(pay);
        }
        card.append(head, summary, actions);
        list.append(card);
      }
    } catch (error) {
      list.replaceChildren(node("p", error.message || "Could not load your orders.", "customer-feedback"));
      if (error.status === 401) {
        const link = node("a", "Sign in to view your orders", "btn btn--primary");
        link.href = `/login/?next=${encodeURIComponent("/account/orders/")}`;
        list.append(link);
      }
    }
  }
  load();
}