import { apiGet, apiPost } from "../api/client.js";

const root = document.querySelector("[data-business-workspace]");
if (root) {
  const list = root.querySelector("[data-business-list]");
  const message = root.querySelector("[data-workspace-message]");
  const logout = root.querySelector("[data-logout]");
  const login = () => window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);

  logout?.addEventListener("click", async () => {
    const refresh = sessionStorage.getItem("refresh_token");
    try {
      if (refresh) await apiPost("/auth/logout/", { refresh });
    } catch {
      // Expired refresh tokens still clear the local session.
    } finally {
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("refresh_token");
      sessionStorage.removeItem("user");
      window.location.assign("/login/");
    }
  });

  const element = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };

  const render = (businesses) => {
    list.replaceChildren();
    if (!businesses.length) {
      const empty = element("section", undefined, "portal-empty");
      empty.append(element("div", "＋", "portal-empty__icon"));
      empty.append(element("h2", "Create your first business"));
      empty.append(element("p", "Set up a business workspace to manage its profile, products and operations."));
      const action = element("a", "Create a business →", "portal-button portal-button--primary");
      action.href = "/businesses/new/";
      empty.append(action);
      list.append(empty);
      return;
    }

    for (const business of businesses) {
      const card = element("a", undefined, "portal-business-card");
      card.href = `/businesses/${encodeURIComponent(business.id)}/manage/`;
      const mark = element("span", (business.name || "B").slice(0, 1).toUpperCase(), "portal-business-card__mark");
      const body = element("span", undefined, "portal-business-card__body");
      body.append(element("strong", business.name));
      body.append(element("small", "Open business workspace"));
      body.append(element("span", String(business.approval_status || "Workspace").toLowerCase().replaceAll("_", " "), "portal-business-card__status"));
      card.append(mark, body, element("span", "→", "portal-business-card__arrow"));
      list.append(card);
    }
  };

  if (!sessionStorage.getItem("access_token")) {
    login();
  } else {
    // /auth/me/ already contains the permitted business list and destination.
    // Reusing it avoids a second membership query and keeps routing consistent.
    apiGet("/auth/me/")
      .then((user) => {
        if (user.destination === "/platform/") {
          window.location.replace("/platform/");
          return;
        }
        const businesses = Array.isArray(user.businesses) ? user.businesses : [];
        if (businesses.length === 1) {
          window.location.replace(user.destination || `/businesses/${encodeURIComponent(businesses[0].id)}/manage/`);
          return;
        }
        render(businesses);
        if (message) {
          message.textContent = businesses.length
            ? `${businesses.length} business workspaces available.`
            : "No business workspaces are connected to this account yet.";
        }
      })
      .catch((error) => {
        if (error.status === 401) login();
        else if (message) message.textContent = error.message || "Business workspaces could not be loaded.";
      });
  }
}
