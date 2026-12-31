import { apiGet, apiPost } from "../api/client.js";

const root = document.querySelector("[data-business-team]");
if (root) {
  const businessId = root.dataset.businessId;
  const membersNode = root.querySelector("[data-member-list]");
  const invitesNode = root.querySelector("[data-invitation-list]");
  const roleSelect = root.querySelector("[data-invite-role]");
  const form = root.querySelector("[data-invite-form]");
  const message = root.querySelector("[data-invite-message]");
  const submit = root.querySelector("[data-invite-submit]");
  const base = `/businesses/${encodeURIComponent(businessId)}`;

  const el = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };

  const accessLabels = {
    BUSINESS_OWNER: "Full business access",
    BUSINESS_ADMIN: "Business operations",
    PRODUCT_MANAGER: "Product catalogue",
    INVENTORY_MANAGER: "Inventory operations",
    ORDER_MANAGER: "Order management",
    SALES_EMPLOYEE: "Sales support",
    CUSTOMER_SUPPORT: "Customer support",
  };

  const handleError = (error) => {
    if (error.status === 401) {
      window.location.assign(`/login/?next=${encodeURIComponent(window.location.pathname)}`);
      return true;
    }
    return false;
  };

  async function loadTeam() {
    try {
      const results = await Promise.allSettled([
        apiGet(`${base}/members/`),
        apiGet(`${base}/invitations/`),
        apiGet(`${base}/roles/`),
      ]);
      const members = results[0].status === "fulfilled" ? results[0].value : [];
      const invitations = results[1].status === "fulfilled" ? results[1].value : [];
      const roles = results[2].status === "fulfilled" ? results[2].value : [];
      membersNode.replaceChildren();
      if (results[0].status === "rejected") {
        membersNode.append(el("p", results[0].reason.message || "Members could not be loaded.", "portal-notice"));
      }
      if (!members.length) membersNode.append(el("p", "No active team members.", "portal-notice"));
      for (const member of members) {
        const row = el("article", undefined, "business-data-row");
        const details = el("div", undefined, "business-data-row__main");
        details.append(el("strong", member.name || member.email));
        details.append(el("small", member.email));
        row.append(details, el("span", String(member.status_value || "ACTIVE").toLowerCase(), "business-data-row__status"));
        membersNode.append(row);
      }

      invitesNode.replaceChildren();
      if (results[1].status === "rejected") {
        invitesNode.append(el("p", results[1].reason.message || "Invitations could not be loaded.", "portal-notice"));
      }
      const pending = invitations.filter((invite) => invite.status === "PENDING");
      if (!pending.length) invitesNode.append(el("p", "There are no pending invitations.", "portal-notice"));
      for (const invite of pending) {
        const row = el("article", undefined, "business-data-row");
        const details = el("div", undefined, "business-data-row__main");
        details.append(el("strong", invite.email));
        details.append(el("small", `Expires ${new Date(invite.expires_at).toLocaleDateString("en-RW")}`));
        row.append(details, el("span", "Invitation sent", "business-data-row__status"));
        invitesNode.append(row);
      }

      roleSelect.replaceChildren(el("option", "Select access profile"));
      if (results[2].status === "fulfilled") {
        for (const role of roles) {
          const option = el("option", accessLabels[role.name] || role.description || "Custom access profile");
          option.value = role.id;
          roleSelect.append(option);
        }
      } else {
        const inviteSection = form?.closest("[data-permission]");
        if (inviteSection) inviteSection.hidden = true;
      }
    } catch (error) {
      if (handleError(error)) return;
      for (const node of [membersNode, invitesNode]) {
        node.replaceChildren(el("p", error.message || "Team information could not be loaded.", "portal-notice"));
      }
    }
  }

  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    submit.textContent = "Sending…";
    message.textContent = "";
    const values = new FormData(form);
    try {
      await apiPost(`${base}/invitations/`, {
        email: String(values.get("email") || "").trim(),
        role_id: values.get("role_id"),
      });
      form.reset();
      message.textContent = "Invitation sent.";
      await loadTeam();
    } catch (error) {
      if (handleError(error)) return;
      message.textContent = error.message || "The invitation could not be sent.";
    } finally {
      submit.disabled = false;
      submit.textContent = "Send invitation";
    }
  });

  loadTeam();
}
