import { listPaymentSubmissions, reviewPayment } from "../api/commerce.api.js";

const root = document.querySelector("[data-business-payment-reviews]");
if (root) {
  const businessId = root.dataset.businessId;
  const list = root.querySelector("[data-payment-review-list]");

  const el = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };

  async function loadSubmissions() {
    list.replaceChildren(el("p", "Loading payment submissions…", "portal-notice"));
    try {
      const submissions = await listPaymentSubmissions(businessId);
      const pending = submissions.filter((item) => item.status === "SUBMITTED");
      root.querySelector("[data-payment-pending]").textContent = pending.length;
      root.querySelector("[data-payment-verified]").textContent = submissions.filter((item) => item.status === "VERIFIED").length;
      root.querySelector("[data-payment-rejected]").textContent = submissions.filter((item) => item.status === "REJECTED").length;
      list.replaceChildren();
      if (!submissions.length) {
        list.append(el("p", "No payment submissions have been received yet.", "portal-notice"));
        return;
      }

      for (const payment of submissions) {
        const row = el("article", undefined, "business-data-row");
        const details = el("div", undefined, "business-data-row__main");
        details.append(el("strong", payment.transaction_reference || "Payment submission"));
        details.append(el("small", `Order …${String(payment.order || "").slice(-8)} · ${payment.payer_phone || "Phone not provided"} · ${new Date(payment.created_at).toLocaleDateString("en-RW")}`));
        const amount = el("strong", `${payment.amount} RWF`, "business-data-row__value");
        const status = el("span", String(payment.status).toLowerCase(), "business-data-row__status");
        row.append(details, amount, status);

        if (payment.status === "SUBMITTED") {
          const actions = el("div", undefined, "business-data-row__actions");
          const verify = el("button", "Verify", "portal-button portal-button--primary");
          verify.type = "button";
          verify.addEventListener("click", async () => {
            verify.disabled = true;
            try {
              await reviewPayment(businessId, payment.id, "verify");
              await loadSubmissions();
            } catch (error) {
              verify.disabled = false;
              const feedback = root.querySelector("[data-portal-error]");
              if (feedback) feedback.textContent = error.message || "Payment verification failed.";
            }
          });
          const reject = el("button", "Reject", "portal-button portal-button--quiet");
          reject.type = "button";
          reject.addEventListener("click", async () => {
            const note = window.prompt("Optional reason for rejecting this payment:", "");
            if (note === null) return;
            reject.disabled = true;
            try {
              await reviewPayment(businessId, payment.id, "reject", note.trim());
              await loadSubmissions();
            } catch (error) {
              reject.disabled = false;
              const feedback = root.querySelector("[data-portal-error]");
              if (feedback) feedback.textContent = error.message || "Payment rejection failed.";
            }
          });
          actions.append(verify, reject);
          row.append(actions);
        }
        list.append(row);
      }
    } catch (error) {
      if (error.status === 401) {
        window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
        return;
      }
      list.replaceChildren(el("p", error.message || "Payment submissions could not be loaded.", "portal-notice"));
    }
  }

  loadSubmissions();
}
