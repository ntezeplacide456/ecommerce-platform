import { apiGet } from "../api/client.js";

const root = document.querySelector("[data-access-gateway]");
if (root) {
  const message = root.querySelector("[data-gateway-message]");
  const token = sessionStorage.getItem("access_token");

  if (!token) {
    window.location.replace("/login/?next=/access/");
  } else {
    apiGet("/auth/me/")
      .then((user) => {
        const destination = user.destination || "/account/profile/";
        if (destination === window.location.pathname) {
          window.location.replace("/account/profile/");
          return;
        }
        window.location.replace(destination);
      })
      .catch((error) => {
        if (message) message.textContent = error.status === 401
          ? "Your session has expired. Please sign in again."
          : "We could not verify your access. Please try again.";
        if (error.status === 401) {
          sessionStorage.removeItem("access_token");
          sessionStorage.removeItem("refresh_token");
          sessionStorage.removeItem("user");
          window.location.replace("/login/?next=/access/");
        }
      });
  }
}
