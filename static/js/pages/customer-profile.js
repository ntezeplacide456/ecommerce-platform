import { getMyProfile, updateMyProfile, changeMyPassword } from "../api/commerce.api.js";

const root = document.querySelector("[data-customer-profile]");
if (root) {
  const form = root.querySelector("[data-profile-form]");
  const message = root.querySelector("[data-profile-message]");
  const save = root.querySelector("[data-profile-save]");
  const initials = root.querySelector("[data-profile-initials]");
  const verification = root.querySelector("[data-profile-verification]");
  async function load() {
    try {
      const profile = await getMyProfile();
      form.elements.first_name.value = profile.first_name || "";
      form.elements.last_name.value = profile.last_name || "";
      form.elements.email.value = profile.email || "";
      form.elements.phone_number.value = profile.phone_number || "";
      initials.textContent = [profile.first_name, profile.last_name].filter(Boolean).map((v) => v[0]).join("").toUpperCase() || "GG";
      verification.textContent = `Email ${profile.email_verified ? "verified" : "not verified"} · Phone ${profile.phone_verified ? "verified" : "not verified"}`;
    } catch (error) {
      message.textContent = error.message || "Could not load your profile.";
      save.disabled = true;
      if (error.status === 401) {
        const link = document.createElement("a");
        link.href = `/login/?next=${encodeURIComponent("/account/profile/")}`;
        link.textContent = "Sign in to manage your profile";
        message.append(" ", link);
      }
    }
  }
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    save.disabled = true; save.textContent = "Saving…"; message.textContent = "";
    try {
      const result = await updateMyProfile({
        first_name: form.elements.first_name.value.trim(),
        last_name: form.elements.last_name.value.trim(),
        phone_number: form.elements.phone_number.value.trim(),
      });
      message.textContent = "Your profile has been updated.";
      initials.textContent = [result.first_name, result.last_name].filter(Boolean).map((v) => v[0]).join("").toUpperCase() || "GG";
    } catch (error) { message.textContent = error.message || "Could not save your profile."; }
    finally { save.disabled = false; save.textContent = "Save changes"; }
  });
  const passwordForm = root.querySelector("[data-password-form]");
  const passwordMessage = root.querySelector("[data-password-message]");
  const passwordSave = root.querySelector("[data-password-save]");
  passwordForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (passwordForm.elements.password.value !== passwordForm.elements.password_confirm.value) {
      passwordMessage.textContent = "The new passwords do not match."; return;
    }
    passwordSave.disabled = true; passwordSave.textContent = "Updating…"; passwordMessage.textContent = "";
    const values = new FormData(passwordForm);
    try {
      const result = await changeMyPassword({
        current_password: values.get("current_password"),
        password: values.get("password"),
        password_confirm: values.get("password_confirm"),
      });
      passwordMessage.textContent = result.detail || "Password updated. Please sign in again if prompted.";
      passwordForm.reset();
    } catch (error) {
      passwordMessage.textContent = error.message || "Could not update your password.";
    } finally {
      passwordSave.disabled = false; passwordSave.textContent = "Update password";
    }
  });
  load();
}