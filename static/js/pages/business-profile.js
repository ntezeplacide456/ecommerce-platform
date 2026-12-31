import { getBusiness, updateBusiness } from "../api/businesses.api.js";

const root = document.querySelector("[data-business-profile]");
if (root) {
  const businessId = root.dataset.businessId;
  const form = root.querySelector("[data-profile-form]");
  const message = root.querySelector("[data-profile-message]");
  const submit = root.querySelector("[data-profile-submit]");
  const fields = ["name", "description", "contact_email", "contact_phone", "country", "city", "address"];

  const redirectLogin = () => window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);

  if (!sessionStorage.getItem("access_token")) redirectLogin();
  else {
    getBusiness(businessId)
      .then((business) => {
        for (const key of fields) {
          const input = form.elements.namedItem(key);
          if (input) input.value = business[key] || "";
        }
      })
      .catch((error) => {
        if (error.status === 401) redirectLogin();
        else if (message) message.textContent = error.message || "Business details could not be loaded.";
      });
  }

  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    submit.textContent = "Saving…";
    message.textContent = "";
    const values = new FormData(form);
    const payload = Object.fromEntries(fields.map((key) => [key, String(values.get(key) || "").trim()]));
    try {
      await updateBusiness(businessId, payload);
      message.textContent = "Business profile saved.";
    } catch (error) {
      if (error.status === 401) redirectLogin();
      else message.textContent = error.message || "Your changes could not be saved.";
    } finally {
      submit.disabled = false;
      submit.textContent = "Save changes";
    }
  });
}
