import { getOrderPaymentInstructions, submitOfflinePayment } from "../api/commerce.api.js";

const root = document.querySelector("[data-order-payment]");
if (root) {
  const orderId = root.dataset.orderId;
  const instructionsEl = root.querySelector("[data-payment-instructions]");
  const form = root.querySelector("[data-payment-submit]");
  const methodSelect = root.querySelector("[data-payment-method]");
  const message = root.querySelector("[data-payment-message]");
  const submit = root.querySelector("[data-payment-submit-button]");
  const el = (tag, text, className) => {
    const item = document.createElement(tag);
    if (text !== undefined) item.textContent = text;
    if (className) item.className = className;
    return item;
  };

  async function load() {
    try {
      const data = await getOrderPaymentInstructions(orderId);
      const number = root.querySelector("[data-payment-order-number]");
      if (number) number.textContent = `Order ${data.order_number}`;
      const amount = form.elements.amount;
      if (amount) {
        amount.value = data.amount_due;
        amount.setAttribute("aria-label", `Amount paid in ${data.currency}`);
        const label = form.querySelector('label[for="payment-amount"] span');
        if (label) label.textContent = `Amount paid (${data.currency})`;
      }
      const methods = new Map();
      instructionsEl.replaceChildren();
      for (const item of data.items || []) {
        const section = el("section", undefined, "stack");
        section.append(el("h3", item.product_name, "h4"));
        section.append(el("p", `${item.quantity} × ${item.line_total} ${data.currency}`));
        if (!item.payment_methods?.length) {
          section.append(el("p", "The business has not configured payment instructions for this product.", "text-muted"));
        }
        for (const method of item.payment_methods || []) {
          if (method.scope === "BUSINESS" || (data.items || []).length === 1) methods.set(method.id, method);
          const detail = method.method_type === "MOMO_PAY"
            ? `MoMo Pay code: ${method.payment_code} — ${method.recipient_name}`
            : `Send to ${method.phone_number} — ${method.recipient_name}`;
          section.append(el("p", detail));
          if (method.instructions) section.append(el("p", method.instructions, "text-muted"));
        }
        instructionsEl.append(section);
      }
      methodSelect.replaceChildren();
      for (const method of methods.values()) {
        const label = method.scope === "PRODUCT" ? `${method.recipient_name} (product payment)` : `${method.recipient_name} (business)`;
        const option = el("option", label);
        option.value = method.id;
        methodSelect.append(option);
      }
      if (!methods.size) {
        methodSelect.append(el("option", "No payment methods available"));
        submit.disabled = true;
      }
    } catch (error) {
      instructionsEl.textContent = error.message || "Could not load payment instructions.";
      submit.disabled = true;
      if (error.status === 401) {
        const link = el("a", "Sign in to view payment instructions", "btn btn--primary");
        link.href = `/login/?next=${encodeURIComponent(window.location.pathname)}`;
        instructionsEl.append(link);
      }
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    message.textContent = "Submitting…";
    const values = new FormData(form);
    try {
      await submitOfflinePayment(orderId, {
        payment_method: values.get("payment_method"),
        amount: values.get("amount"),
        payer_phone: values.get("payer_phone"),
        transaction_reference: values.get("transaction_reference"),
        proof_url: values.get("proof_url"),
      });
      message.textContent = "Payment details submitted. Your order will remain pending until the business verifies your transfer.";
      form.reset();
    } catch (error) {
      message.textContent = error.message || "Could not submit payment details.";
      submit.disabled = false;
    }
  });

  load();
}
