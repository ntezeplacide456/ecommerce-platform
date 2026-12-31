import { apiGet, apiPost } from "../api/client.js";

const root = document.querySelector("[data-platform-portal]");
if (root) {
  const message = root.querySelector("[data-platform-message]");
  const stats = root.querySelector("[data-platform-stats]");
  const pending = root.querySelector("[data-pending-businesses]");
  const platformCapabilities = new Set();

  const login = () => window.location.replace(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
  const node = (tag, text, className) => {
    const item = document.createElement(tag);
    if (text !== undefined) item.textContent = text;
    if (className) item.className = className;
    return item;
  };

  const clearSession = () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");
    sessionStorage.removeItem("user");
  };

  root.querySelector("[data-logout]")?.addEventListener("click", async () => {
    const refresh = sessionStorage.getItem("refresh_token");
    try {
      if (refresh) await apiPost("/auth/logout/", { refresh });
    } catch {
      // Local session cleanup still takes place if the refresh token has expired.
    } finally {
      clearSession();
      window.location.replace("/login/");
    }
  });

  if (!sessionStorage.getItem("access_token")) {
    login();
  } else {
    apiGet("/auth/me/")
      .then((user) => {
        if (user.destination !== "/platform/") {
          window.location.replace(user.destination || "/access/");
          return null;
        }
        (user.platform_capabilities || []).forEach((code) => platformCapabilities.add(code));
        return Promise.allSettled([
          apiGet("/platform/overview/"),
          apiGet("/platform/businesses/pending/"),
        ]);
      })
      .then((results) => {
        if (!results) return;
        const [overviewResult, pendingResult] = results;
        if (overviewResult.status === "fulfilled") {
          const overview = overviewResult.value;
          stats.replaceChildren();
          const cards = [
            ["Registered users", overview.registered_users],
            ["Businesses", overview.total_businesses],
            ["Awaiting review", overview.pending_approvals],
            ["Published", overview.published_businesses],
          ];
          for (const [label, value] of cards) {
            const card = node("article", undefined, "portal-stat");
            card.append(
              node("small", label),
              node("strong", new Intl.NumberFormat().format(value || 0)),
            );
            stats.append(card);
          }
        } else if (overviewResult.reason?.status === 401) {
          clearSession();
          login();
          return;
        }

        pending.replaceChildren();
        if (pendingResult.status === "fulfilled") {
          const businesses = pendingResult.value;
          if (!businesses.length) {
            pending.append(node("p", "There are no business applications awaiting review.", "portal-notice"));
          }
          for (const business of businesses) {
            const row = node("article", undefined, "portal-review-row");
            const details = node("div");
            details.append(node("strong", business.name));
            details.append(node(
              "small",
              `Submitted ${business.submitted_at ? new Date(business.submitted_at).toLocaleDateString() : "recently"}`,
            ));
            const approve = node("button", "Approve", "portal-button portal-button--primary");
            approve.type = "button";
            approve.hidden = !platformCapabilities.has("*")
              && !platformCapabilities.has("platform.business.approve");
            approve.addEventListener("click", async () => {
              approve.disabled = true;
              try {
                await apiPost(
                  `/platform/businesses/${encodeURIComponent(business.id)}/approve/`,
                  {},
                );
                row.remove();
                if (message) message.textContent = `${business.name} was approved.`;
              } catch (error) {
                approve.disabled = false;
                if (message) message.textContent = error.message || "Approval failed.";
              }
            });
            const reject = node("button", "Reject", "portal-button portal-button--quiet");
            reject.type = "button";
            reject.hidden = !platformCapabilities.has("*")
              && !platformCapabilities.has("platform.business.reject");
            reject.addEventListener("click", async () => {
              const reason = window.prompt("Reason for rejecting this business application:");
              if (!reason?.trim()) return;
              reject.disabled = true;
              try {
                await apiPost(
                  `/platform/businesses/${encodeURIComponent(business.id)}/reject/`,
                  { reason: reason.trim() },
                );
                row.remove();
                if (message) message.textContent = `${business.name} was rejected.`;
              } catch (error) {
                reject.disabled = false;
                if (message) message.textContent = error.message || "Rejection failed.";
              }
            });
            row.append(details, approve, reject);
            pending.append(row);
          }
        } else if (pendingResult.reason?.status === 401) {
          clearSession();
          login();
          return;
        } else {
          pending.append(node(
            "p",
            pendingResult.reason?.status === 403
              ? "Your current access does not include business application reviews."
              : "Business applications could not be loaded.",
            "portal-notice",
          ));
        }

        if (message) message.textContent = "Platform workspace loaded.";
      })
      .catch((error) => {
        if (error.status === 401) {
          clearSession();
          login();
        } else if (message) {
          message.textContent = error.message || "Platform access could not be verified.";
        }
      });
  }
}
