import { apiGet, apiPost } from "../api/client.js";

const root = document.querySelector("[data-business-portal]");
if (root) {
  const businessId = root.dataset.businessId;
  const sidebarToggle = root.querySelector("[data-sidebar-toggle]");
  const login = () => {
    const next = encodeURIComponent(window.location.pathname);
    window.location.replace(`/login/?next=${next}`);
  };

  const clearSession = () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");
    sessionStorage.removeItem("user");
  };

  const logout = async () => {
    const refresh = sessionStorage.getItem("refresh_token");
    try {
      if (refresh) await apiPost("/auth/logout/", { refresh });
    } catch {
      // Clear the local session even when the refresh token has expired.
    } finally {
      clearSession();
      window.location.replace("/login/");
    }
  };

  root.querySelector("[data-logout]")?.addEventListener("click", logout);
  sidebarToggle?.addEventListener("click", () => {
    const open = root.classList.toggle("is-sidebar-open");
    sidebarToggle.setAttribute("aria-expanded", String(open));
  });

  root.addEventListener("click", (event) => {
    if (root.classList.contains("is-sidebar-open") && event.target.closest(".business-main")) {
      root.classList.remove("is-sidebar-open");
      sidebarToggle?.setAttribute("aria-expanded", "false");
    }
  });

  if (!sessionStorage.getItem("access_token")) {
    login();
  } else {
    apiGet("/auth/me/")
      .then((user) => {
        // Platform access always wins, including accounts that also own businesses.
        if (user.destination === "/platform/") {
          window.location.replace("/platform/");
          return;
        }

        const business = (user.businesses || []).find((item) => String(item.id) === String(businessId));
        if (!business) {
          window.location.replace(user.destination || "/access/");
          return;
        }

        const capabilities = new Set(business.capabilities || []);
        root.querySelectorAll("[data-permission]").forEach((node) => {
          node.hidden = !capabilities.has(node.dataset.permission);
        });
        root.querySelectorAll("[data-permission-any]").forEach((node) => {
          const required = node.dataset.permissionAny.split(",").map((value) => value.trim());
          node.hidden = !required.some((permission) => capabilities.has(permission));
        });

        const name = business.name || "Business workspace";
        root.querySelectorAll("[data-business-name]").forEach((node) => {
          node.textContent = name;
        });
        root.querySelectorAll("[data-business-initial]").forEach((node) => {
          node.textContent = name.slice(0, 1).toUpperCase();
        });
        const date = root.querySelector("[data-dashboard-date]");
        if (date) {
          date.textContent = new Intl.DateTimeFormat("en-RW", {
            weekday: "short",
            day: "numeric",
            month: "short",
            year: "numeric",
          }).format(new Date());
        }
      })
      .catch((error) => {
        if (error.status === 401) {
          clearSession();
          login();
          return;
        }
        const feedback = root.querySelector("[data-portal-error]");
        if (feedback) {
          feedback.textContent = error.message || "We could not verify your business access.";
        }
      });
  }
}
