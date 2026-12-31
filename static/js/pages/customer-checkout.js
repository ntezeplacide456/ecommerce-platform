import { getCustomerCart, checkout, getMyProfile } from "../api/commerce.api.js";

const root = document.querySelector("[data-customer-checkout]");
if (root) {
  const businessId = root.dataset.businessId;
  const form = root.querySelector("[data-checkout-form]");
  const message = root.querySelector("[data-checkout-message]");
  const submit = root.querySelector("[data-checkout-submit]");
  const itemsEl = root.querySelector("[data-checkout-items]");
  const totalEl = root.querySelector("[data-checkout-total]");
  let cart = null;
  const money = (amount, currency = "RWF") => new Intl.NumberFormat("en-RW", { style: "currency", currency, maximumFractionDigits: 0 }).format(Number(amount || 0));
  const node = (tag, text, cls) => { const el = document.createElement(tag); if (text !== undefined) el.textContent = text; if (cls) el.className = cls; return el; };

  async function load() {
    try {
      const [cartData, profile] = await Promise.all([getCustomerCart(), getMyProfile()]);
      cart = (cartData.carts || []).find((item) => item.business === businessId);
      if (!cart || !cart.items.length) {
        itemsEl.textContent = "There are no items from this business in your cart.";
        submit.disabled = true;
        return;
      }
      itemsEl.replaceChildren();
      for (const item of cart.items) {
        const row = node("div", undefined, "customer-summary__line");
        row.append(node("span", `${item.product_name} × ${item.quantity}`), node("strong", money(Number(item.unit_price) * Number(item.quantity), cart.currency)));
        itemsEl.append(row);
      }
      totalEl.textContent = money(cart.subtotal, cart.currency);
      form.elements.customer_name.value = [profile.first_name, profile.last_name].filter(Boolean).join(" ");
      form.elements.customer_email.value = profile.email || "";
      form.elements.phone.value = profile.phone_number || "";
    } catch (error) {
      message.textContent = error.message || "Could not load checkout details.";
      submit.disabled = true;
      if (error.status === 401) {
        const link = document.createElement("a");
        link.href = `/login/?next=${encodeURIComponent(window.location.pathname)}`;
        link.textContent = "Sign in to continue checkout";
        message.append(" ", link);
      }
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!cart) return;
    submit.disabled = true;
    submit.textContent = "Placing order…";
    message.textContent = "";
    const values = new FormData(form);
    const shipping_address = {
      recipient_name: values.get("customer_name").trim(),
      phone: values.get("phone").trim(),
      address_line1: values.get("address_line1").trim(),
      city: values.get("city").trim(),
      district: values.get("district").trim(),
      province: values.get("province").trim(),
      country: values.get("country").trim(),
      delivery_notes: values.get("delivery_notes").trim(),
    };
    try {
      const order = await checkout(businessId, {
        customer_name: values.get("customer_name").trim(),
        customer_email: values.get("customer_email").trim(),
        shipping_address,
      });
      window.location.assign(`/orders/${encodeURIComponent(order.id)}/pay/`);
    } catch (error) {
      message.textContent = error.message || "Could not place your order. Please review your details and try again.";
      submit.disabled = false;
      submit.textContent = "Place order";
    }
  });
  load();
}