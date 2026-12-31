import { apiGet } from "../api/client.js";
import { createBusiness } from "../api/businesses.api.js";

const root = document.querySelector("[data-business-onboarding]");
if (root) {
  const form = root.querySelector("[data-onboarding-form]");
  const message = root.querySelector("[data-onboarding-message]");
  const submit = root.querySelector("[data-onboarding-submit]");
  const login = () => window.location.replace(`/login/?next=${encodeURIComponent(window.location.pathname)}`);

  if (!sessionStorage.getItem("access_token")) {
    login();
  } else {
    submit.disabled = true;
    apiGet("/auth/me/")
      .then((user) => {
        if (user.destination === "/platform/") {
          window.location.replace("/platform/");
          return;
        }
        submit.disabled = false;
      })
      .catch((error) => {
        if (error.status === 401) {
          sessionStorage.removeItem("access_token");
          sessionStorage.removeItem("refresh_token");
          sessionStorage.removeItem("user");
          login();
          return;
        }
        message.textContent = error.message || "Your account access could not be verified.";
      });
  }

  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    message.textContent = "";
    submit.disabled = true;
    submit.textContent = "Creating workspace…";

    const values = new FormData(form);
    const payload = Object.fromEntries(
      ["name", "description", "contact_email", "contact_phone", "country", "city", "address"]
        .map((key) => [key, String(values.get(key) || "").trim()]),
    );

    try {
      const business = await createBusiness(payload);
      window.location.replace(`/businesses/${encodeURIComponent(business.id)}/manage/`);
    } catch (error) {
      if (error.status === 401) {
        login();
        return;
      }
      message.textContent = error.message || "The business could not be created. Check your details and try again.";
      submit.disabled = false;
      submit.textContent = "Create business →";
    }
  });
}
