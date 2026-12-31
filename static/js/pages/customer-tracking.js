import { getMyOrder } from "../api/commerce.api.js";

const root = document.querySelector("[data-customer-tracking]");
if (root) {
  const orderId = root.dataset.orderId;
  const node = (tag, text, cls) => { const el = document.createElement(tag); if (text !== undefined) el.textContent = text; if (cls) el.className = cls; return el; };
  const money = (amount, currency = "RWF") => new Intl.NumberFormat("en-RW", { style: "currency", currency, maximumFractionDigits: 0 }).format(Number(amount || 0));
  const statuses = ["PENDING_PAYMENT", "CONFIRMED", "PROCESSING", "COMPLETED"];
  const labels = { PENDING_PAYMENT: "Payment pending", CONFIRMED: "Order confirmed", PROCESSING: "Being prepared", COMPLETED: "Completed", CANCELLED: "Cancelled" };

  async function load() {
    try {
      const order = await getMyOrder(orderId);
      root.querySelector("[data-order-number]").textContent = `Order ${order.number}`;
      const progress = root.querySelector("[data-order-progress]");
      progress.replaceChildren();
      if (order.status === "CANCELLED") progress.append(node("p", "This order was cancelled.", "customer-status customer-status--cancelled"));
      else {
        const steps = node("ol", undefined, "customer-timeline");
        const current = statuses.indexOf(order.status);
        statuses.forEach((status, index) => {
          const step = node("li", undefined, index <= current ? "is-complete" : "");
          step.append(node("span", "", "customer-timeline__dot"), node("strong", labels[status]));
          steps.append(step);
        });
        progress.append(steps);
      }
      const items = root.querySelector("[data-tracking-items]");
      items.replaceChildren(node("h3", "Items", "h4"));
      for (const item of order.items || []) {
        const row = node("div", undefined, "customer-summary__line");
        row.append(node("span", `${item.product_name} × ${item.quantity}`), node("strong", money(item.line_total, order.currency)));
        items.append(row);
      }
      const payment = root.querySelector("[data-order-payment-status]");
      payment.replaceChildren();
      if (!(order.payments || []).length) payment.append(node("p", order.status === "PENDING_PAYMENT" ? "No payment has been submitted yet." : "No payment record available.", "text-muted"));
      else if (order.payments.some((entry) => entry.status === "SUBMITTED")) {
        payment.append(node("p", "Your payment details have been submitted and are awaiting business verification.", "text-muted"));
      }
      for (const p of order.payments || []) {
        payment.append(node("p", `${p.status}: ${p.transaction_reference}`, `customer-status customer-status--${p.status.toLowerCase()}`));
        if (p.review_note) payment.append(node("small", p.review_note, "text-muted"));
      }
      const address = order.shipping_address || {};
      root.querySelector("[data-tracking-address]").replaceChildren(
        node("p", address.recipient_name || order.customer_name),
        node("p", address.phone || ""),
        node("p", [address.address_line1, address.city, address.district, address.province, address.country].filter(Boolean).join(", ")),
        node("p", address.delivery_notes || "")
      );
      const payLink = root.querySelector("[data-track-pay]");
      payLink.href = `/orders/${encodeURIComponent(order.id)}/pay/`;
      payLink.hidden = order.status !== "PENDING_PAYMENT";
    } catch (error) {
      const progress = root.querySelector("[data-order-progress]");
      progress.textContent = error.message || "Could not load order tracking.";
      if (error.status === 401) {
        const link = node("a", "Sign in to view this order", "btn btn--primary");
        link.href = `/login/?next=${encodeURIComponent(window.location.pathname)}`;
        progress.append(link);
      }
    }
  }
  load();
}