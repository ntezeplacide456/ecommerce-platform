import { apiPost } from "../api/client.js";

const form = document.querySelector("[data-customer-login]");
if (form) {
  const message = form.querySelector("[data-login-message]");
  const submit = form.querySelector("[data-login-submit]");
  const params = new URLSearchParams(window.location.search);
  const requested = params.get("next") || "/account/profile/";
  let next = "/account/profile/";
  try {
    const destination = new URL(requested, window.location.origin);
    if (destination.origin === window.location.origin) {
      next = `${destination.pathname}${destination.search}${destination.hash}`;
    }
  } catch {
    // Keep the safe account-profile fallback for malformed destinations.
  }
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true; submit.textContent = "Signing in…"; message.textContent = "";
    try {
      const values = new FormData(form);
      const result = await apiPost("/auth/login/", { email: values.get("email"), password: values.get("password") });
      sessionStorage.setItem("access_token", result.access);
      sessionStorage.setItem("refresh_token", result.refresh);
      sessionStorage.setItem("user", JSON.stringify(result.user || {}));
      window.location.assign(next);
    } catch (error) {
      message.textContent = error.message || "Unable to sign in. Check your details and try again.";
      submit.disabled = false; submit.textContent = "Sign in";
    }
  });
}