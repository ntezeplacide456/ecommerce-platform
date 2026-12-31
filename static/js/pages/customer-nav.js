import { apiPost } from "../api/client.js";

document.querySelectorAll("[data-customer-logout]").forEach((button) => {
  button.addEventListener("click", async () => {
    button.disabled = true;
    try {
      const refresh = sessionStorage.getItem("refresh_token");
      if (refresh) await apiPost("/auth/logout/", { refresh });
    } catch {
      // Always clear local credentials even if the server rejects an expired token.
    } finally {
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("refresh_token");
      sessionStorage.removeItem("user");
      window.location.assign("/");
    }
  });
});
