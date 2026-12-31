import { apiPost } from "../api/client.js";

const guestNav = document.querySelector("[data-guest-nav]");
const accountNav = document.querySelector("[data-authenticated-nav]");
const authenticated = Boolean(sessionStorage.getItem("access_token"));
if (guestNav) guestNav.hidden = authenticated;
if (accountNav) accountNav.hidden = !authenticated;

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
