import { getCustomerCart, updateCartItem, deleteCartItem } from "../api/commerce.api.js";

const root = document.querySelector("[data-customer-cart]");
if (root) {
  const groups = root.querySelector("[data-cart-groups]");
  const message = root.querySelector("[data-cart-message]");
  const money = (amount, currency = "RWF") => new Intl.NumberFormat("en-RW", { style: "currency", currency, maximumFractionDigits: 0 }).format(Number(amount || 0));
  const node = (tag, text, cls) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };

  async function load() {
    groups.replaceChildren(node("p", "Loading your cart…", "customer-loading"));
    try {
      const data = await getCustomerCart();
      render(data.carts || []);
    } catch (error) {
      groups.replaceChildren(node("p", error.message || "Could not load your cart.", "customer-feedback"));
      if (error.status === 401) {
        const link = node("a", "Sign in to view your cart", "btn btn--primary");
        link.href = `/login/?next=${encodeURIComponent("/cart/")}`;
        groups.append(link);
      }
    }
  }

  function render(carts) {
    groups.replaceChildren();
    let itemCount = 0;
    const totalsByCurrency = new Map();
    for (const cart of carts) {
      const section = node("section", undefined, "customer-cart-business");
      const header = node("header", undefined, "customer-cart-business__header");
      const title = node("div");
      title.append(node("span", "SOLD BY", "eyebrow"), node("h2", cart.business_name, "h3"));
      header.append(title, node("span", `${cart.items.length} item${cart.items.length === 1 ? "" : "s"}`, "customer-muted"));
      section.append(header);
      const list = node("div", undefined, "customer-cart-items");
      for (const item of cart.items) {
        itemCount += Number(item.quantity);
        totalsByCurrency.set(cart.currency, (totalsByCurrency.get(cart.currency) || 0) + Number(item.unit_price) * Number(item.quantity));
        const row = node("article", undefined, "customer-cart-item");
        const details = node("div", undefined, "customer-cart-item__details");
        details.append(node("strong", item.product_name), node("span", money(item.unit_price, cart.currency)));
        const controls = node("div", undefined, "customer-cart-item__controls");
        const quantity = node("input");
        quantity.className = "input customer-quantity";
        quantity.type = "number";
        quantity.min = "1";
        quantity.max = "999";
        quantity.value = item.quantity;
        quantity.setAttribute("aria-label", `Quantity for ${item.product_name}`);
        quantity.addEventListener("change", async () => {
          const value = Number(quantity.value);
          if (!Number.isInteger(value) || value < 1 || value > 999) {
            message.textContent = "Quantity must be between 1 and 999.";
            await load();
            return;
          }
          try { await updateCartItem(item.id, value); message.textContent = "Cart updated."; await load(); }
          catch (error) { message.textContent = error.message || "Could not update quantity."; await load(); }
        });
        const remove = node("button", "Remove", "customer-remove");
        remove.type = "button";
        remove.addEventListener("click", async () => {
          remove.disabled = true;
          try { await deleteCartItem(item.id); message.textContent = "Item removed."; await load(); }
          catch (error) { message.textContent = error.message || "Could not remove item."; remove.disabled = false; }
        });
        controls.append(quantity, remove);
        row.append(details, controls);
        list.append(row);
      }
      section.append(list);
      const footer = node("footer", undefined, "customer-cart-business__footer");
      footer.append(node("span", "Business subtotal"), node("strong", money(cart.subtotal, cart.currency)));
      const checkout = node("a", "Continue to checkout", "btn btn--primary");
      checkout.href = `/checkout/${encodeURIComponent(cart.business)}/`;
      footer.append(checkout);
      section.append(footer);
      groups.append(section);
    }
    if (!carts.length) {
      const empty = node("div", undefined, "customer-empty");
      empty.append(node("h2", "Your cart is empty", "h3"), node("p", "Explore the marketplace and add something you love."));
      const link = node("a", "Browse products", "btn btn--primary");
      link.href = "/catalog/";
      empty.append(link);
      groups.append(empty);
    }
    root.querySelector("[data-cart-business-count]").textContent = String(carts.length);
    root.querySelector("[data-cart-item-count]").textContent = String(itemCount);
    root.querySelector("[data-cart-total]").textContent = totalsByCurrency.size
      ? [...totalsByCurrency.entries()].map(([currency, amount]) => money(amount, currency)).join(" · ")
      : money(0);
  }
  load();
}