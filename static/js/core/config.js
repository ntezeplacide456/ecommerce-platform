export function getApiBase() {
  const meta = document.querySelector('meta[name="gura-api-base"]');
  return (meta?.content || "/api/v1").replace(/\/$/, "");
}