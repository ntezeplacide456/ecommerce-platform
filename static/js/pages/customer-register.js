import { apiPost } from "../api/client.js";

const form = document.querySelector("[data-customer-register]");
if (form) {
  const message = form.querySelector("[data-register-message]");
  const submit = form.querySelector("[data-register-submit]");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (form.elements.password.value !== form.elements.password_confirm.value) {
      message.textContent = "Your passwords do not match."; return;
    }
    submit.disabled = true; submit.textContent = "Creating account…"; message.textContent = "";
    const values = new FormData(form);
    try {
      const result = await apiPost("/auth/register/", {
        first_name: values.get("first_name").trim(),
        last_name: values.get("last_name").trim(),
        email: values.get("email").trim(),
        password: values.get("password"),
        password_confirm: values.get("password_confirm"),
      });
      message.textContent = result.detail || "Account created. Check your email for verification instructions.";
      form.reset();
      submit.textContent = "Account created";
    } catch (error) {
      message.textContent = error.message || "Could not create your account.";
      submit.disabled = false; submit.textContent = "Create account";
    }
  });
}