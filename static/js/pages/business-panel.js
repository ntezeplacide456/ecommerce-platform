import { apiGet, apiPost } from "../api/client.js";

const root = document.querySelector("[data-business-panel]");

if (root) {
  const businessId = root.dataset.businessId;
  const errorNode = root.querySelector("[data-dashboard-error]");
  const toggle = root.querySelector("[data-sidebar-toggle]");
  const alertNode = root.querySelector("[data-business-alert]");
  const submitButton = root.querySelector("[data-submit-business]");
  const dateNode = root.querySelector("[data-dashboard-date]");

  const login = () => {
    const next = encodeURIComponent(window.location.pathname);
    window.location.assign(`/login/?next=${next}`);
  };

  const set = (key, value) => {
    const node = root.querySelector(`[data-stat="${key}"]`);
    if (!node) return;
    node.textContent = key === "orders.completed_value"
      ? new Intl.NumberFormat("en-RW", { maximumFractionDigits: 0 }).format(Number(value || 0))
      : String(value ?? 0);
  };

  const setText = (selector, value) => {
    const node = root.querySelector(selector);
    if (node) node.textContent = value || "";
  };

  const logout = async () => {
    const refresh = sessionStorage.getItem("refresh_token");
    try {
      if (refresh) await apiPost("/auth/logout/", { refresh });
    } catch {
      // Local credentials are cleared even if the refresh token has expired.
    } finally {
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("refresh_token");
      sessionStorage.removeItem("user");
      window.location.assign("/login/");
    }
  };

  root.querySelector("[data-logout]")?.addEventListener("click", logout);

  toggle?.addEventListener("click", () => {
    const open = root.classList.toggle("is-sidebar-open");
    toggle.setAttribute("aria-expanded", String(open));
  });

  root.addEventListener("click", (event) => {
    if (root.classList.contains("is-sidebar-open") && event.target.closest(".business-main")) {
      root.classList.remove("is-sidebar-open");
      toggle?.setAttribute("aria-expanded", "false");
    }
  });

  if (!sessionStorage.getItem("access_token")) {
    login();
  } else {
    if (dateNode) {
      dateNode.textContent = new Intl.DateTimeFormat("en-RW", {
        weekday: "short",
        day: "numeric",
        month: "short",
        year: "numeric",
      }).format(new Date());
    }

    apiGet(`/businesses/${encodeURIComponent(businessId)}/dashboard/`)
      .then((data) => {
        const business = data.business || {};
        const permissions = data.permissions || {};
        const status = String(business.approval_status || "DRAFT").toLowerCase();

        root.querySelectorAll("[data-permission]").forEach((node) => {
          const permission = node.dataset.permission;
          node.hidden = permissions[permission] !== true;
        });

        setText("[data-business-name]", business.name);
        setText("[data-business-name-inline]", business.name);
        setText("[data-business-name-card]", business.name);
        setText("[data-business-location]", [business.city, business.country].filter(Boolean).join(", "));
        const publicationStatus = String(business.publication_status || "UNPUBLISHED");
        setText("[data-publication-status]", publicationStatus.toLowerCase().replaceAll("_", " "));
        const publishButton = root.querySelector('[data-publication-action="publish"]');
        const unpublishButton = root.querySelector('[data-publication-action="unpublish"]');
        if (publishButton) {
          publishButton.hidden = status !== "approved" ||
            publicationStatus === "PUBLISHED" ||
            permissions["business.publish"] !== true;
        }
        if (unpublishButton) {
          unpublishButton.hidden = status !== "approved" ||
            publicationStatus !== "PUBLISHED" ||
            permissions["business.unpublish"] !== true;
        }
        const initial = root.querySelector("[data-business-initial]");
        if (initial) initial.textContent = (business.name || "B").slice(0, 1).toUpperCase();

        const statusNode = root.querySelector("[data-business-status]");
        if (statusNode) {
          statusNode.className = `business-status business-status--${status}`;
          statusNode.innerHTML = "<i></i>";
          statusNode.append(document.createTextNode(String(business.approval_status || "Draft").replaceAll("_", " ")));
        }

        if (data.products) {
          set("products.total", data.products.total);
          set("products.published", data.products.published);
        }
        if (data.orders) {
          set("orders.total", data.orders.total);
          set("orders.awaiting_payment", data.orders.awaiting_payment);
          set("orders.completed_value", data.orders.completed_value);
        }
        if (data.payments) set("payments.awaiting_review", data.payments.awaiting_review);

        if (status !== "approved") {
          alertNode.hidden = false;
          setText("[data-alert-title]", `Your business is ${status.replaceAll("_", " ")}.`);
          const description = status === "draft"
            ? "Complete your business profile and submit it for review before publishing your storefront."
            : status === "rejected"
              ? business.rejection_reason || "Review the business information and contact support if you need help."
              : "Some business services may remain limited while this status is active.";
          setText("[data-alert-description]", description);
          if (status === "draft" && permissions["business.update"]) submitButton.hidden = false;
        }
      })
      .catch((error) => {
        if (error.status === 401) {
          login();
          return;
        }
        if (error.status === 403 || error.status === 404) {
          window.location.assign("/workspace/");
          return;
        }
        if (errorNode) {
          errorNode.textContent = error.message || "Workspace information could not be loaded. Try again.";
        }
      });
  }

  root.querySelectorAll("[data-publication-action]").forEach((button) => {
    button.addEventListener("click", async () => {
      const action = button.dataset.publicationAction;
      button.disabled = true;
      button.textContent = action === "publish" ? "Publishing…" : "Unpublishing…";
      try {
        await apiPost(
          `/businesses/${encodeURIComponent(businessId)}/${action === "publish" ? "publish" : "unpublish"}/`,
          {},
        );
        window.location.reload();
      } catch (error) {
        button.disabled = false;
        button.textContent = action === "publish" ? "Publish storefront" : "Unpublish storefront";
        if (errorNode) errorNode.textContent = error.message || "Publication status could not be changed.";
      }
    });
  });

  submitButton?.addEventListener("click", async () => {
    submitButton.disabled = true;
    submitButton.textContent = "Submitting…";
    try {
      await apiPost(`/businesses/${encodeURIComponent(businessId)}/submit/`, {});
      window.location.reload();
    } catch (error) {
      submitButton.disabled = false;
      submitButton.textContent = "Submit for review";
      if (errorNode) errorNode.textContent = error.message || "The business could not be submitted.";
    }
  });
}
