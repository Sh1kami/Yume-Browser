import {
  projectLinks, sourceDevUpdatePolicy, shouldShowStarReminder, dismissStarReminder,
} from "../core/support-policy.mjs";

const status = document.getElementById("source-dev-update-status");
const reminder = document.getElementById("star-reminder");
const dismiss = document.getElementById("star-reminder-dismiss");

// The static HTML is readable with JS disabled. Confirm its fixed destinations
// before enabling local support controls; never navigate or fetch on load.
for (const anchor of document.querySelectorAll("[data-project-link]")) {
  const key = anchor.dataset.projectLink;
  if (!Object.hasOwn(projectLinks, key) || anchor.getAttribute("href") !== projectLinks[key]) {
    anchor.removeAttribute("href");
    anchor.setAttribute("aria-disabled", "true");
  }
}
if (status) status.dataset.updateState = sourceDevUpdatePolicy.state;
let storage;
try { storage = sessionStorage; } catch { /* local page-only fallback */ }
if (reminder && dismiss) {
  reminder.hidden = !shouldShowStarReminder(storage);
  dismiss.disabled = false;
  dismiss.addEventListener("click", event => {
    if (!event.isTrusted) return;
    reminder.hidden = true;
    dismissStarReminder(storage);
  });
}
