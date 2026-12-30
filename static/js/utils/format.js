export function formatMoney(amount, currency = "RWF") {
  const num = Number(amount);
  if (Number.isNaN(num)) return `${amount ?? ""} ${currency}`.trim();
  return new Intl.NumberFormat(undefined, {
    style: "currency",
    currency,
    maximumFractionDigits: currency === "RWF" ? 0 : 2,
  }).format(num);
}

const PLACEHOLDER_IMG =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='400' height='500'%3E%3Crect width='100%25' height='100%25' fill='%23F4F5F7'/%3E%3Ctext x='50%25' y='50%25' dominant-baseline='middle' text-anchor='middle' fill='%234A4E57' font-family='system-ui' font-size='16'%3EGura Go%3C/text%3E%3C/svg%3E";

export function getCardImage(product) {
  return product.primary_image || product.images?.[0]?.url || PLACEHOLDER_IMG;
}

export { PLACEHOLDER_IMG };