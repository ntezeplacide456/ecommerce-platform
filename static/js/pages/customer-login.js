import { apiPost } from "../api/client.js";

const form = document.querySelector("[data-customer-login]");
if (form) {
  const message = form.querySelector("[data-login-message]");
  const submit = form.querySelector("[data-login-submit]");
  const params = new URLSearchParams(window.location.search);
  const requested = params.get("next") || "";
  let customerNext = "/account/profile/";

  try {
    if (requested) {
      const destination = new URL(requested, window.location.origin);
      if (destination.origin === window.location.origin) {
        customerNext = `${destination.pathname}${destination.search}${destination.hash}`;
      }
    }
  } catch {
    // Malformed or external destinations fall back to the customer home.
  }

  const isReservedPortalPath = (path) => (
    path === "/access/" ||
    path === "/workspace/" ||
    path === "/platform/" ||
    path.startsWith("/businesses/") && path.includes("/manage")
  );

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    submit.textContent = "Signing in…";
    message.textContent = "";

    try {
      const values = new FormData(form);
      const result = await apiPost("/auth/login/", {
        email: values.get("email"),
        password: values.get("password"),
      });
      const user = result.user || {};
      sessionStorage.setItem("access_token", result.access);
      sessionStorage.setItem("refresh_token", result.refresh);
      sessionStorage.setItem("user", JSON.stringify(user));

      // The server-resolved destination is authoritative for all privileged
      // workspaces. A return URL is only honored for customer-safe destinations.
      const destination = user.destination || "/account/profile/";
      const isPrivilegedDestination =
        destination === "/platform/" ||
        destination === "/workspace/" ||
        destination.startsWith("/businesses/");

      window.location.replace(
        isPrivilegedDestination || isReservedPortalPath(customerNext)
          ? destination
          : customerNext,
      );
    } catch (error) {
      message.textContent = error.message || "Unable to sign in. Check your details and try again.";
      submit.disabled = false;
      submit.textContent = "Sign in";
    }
  });
}
