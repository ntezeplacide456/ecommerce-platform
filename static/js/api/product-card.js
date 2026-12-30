// Creates a product card element. NEVER uses innerHTML with API data.
export function createProductCard(product) {
  const article = document.createElement("article");
  article.className = "product-card";

  const media = document.createElement("a");
  media.className = "product-card__media";
  media.href = `/products/${product.id}/`;
  media.setAttribute("aria-label", product.name || "Product");

  const img = document.createElement("img");
  img.loading = "lazy";
  img.alt = product.name || "";
  img.width = 400;
  img.height = 500;
  // Image field name is a guess — inspect product payload.
  img.src = product.primary_image || product.image || product.thumbnail || "";
  media.appendChild(img);

  const body = document.createElement("div");
  body.className = "product-card__body";

  const title = document.createElement("h3");
  title.className = "product-card__title";
  const titleLink = document.createElement("a");
  titleLink.href = `/products/${product.id}/`;
  titleLink.textContent = product.name || "Untitled product";
  title.appendChild(titleLink);

  const business = document.createElement("p");
  business.className = "product-card__business";
  business.textContent = product.business_name || product.business?.name || "";

  const footer = document.createElement("div");
  footer.className = "product-card__footer";

  const price = document.createElement("span");
  price.className = "price";
  price.textContent = formatPrice(product.price ?? product.effective_price);
  footer.appendChild(price);

  body.append(title, business, footer);
  article.append(media, body);
  return article;
}

function formatPrice(value) {
  if (value == null) return "";
  const n = typeof value === "string" ? Number(value) : value;
  if (!Number.isFinite(n)) return String(value);
  return `${n.toLocaleString("en-RW")} RWF`;
}