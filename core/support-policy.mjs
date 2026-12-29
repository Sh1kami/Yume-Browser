// SPDX-License-Identifier: MPL-2.0
// Fixed navigation-only links for the owner's private Yume repository.
// No account data, API token, issue submission, star action, update endpoint,
// download executable or signature trust is represented in this module.
const REPO = "https://github.com/Sh1kami/Yume-Browser";
export const projectLinks = Object.freeze({
  repository: REPO,
  websiteSource: REPO + "/tree/gh-pages",
  releases: REPO + "/releases",
  bugForm: REPO + "/issues/new?title=Bug%3A%20",
  ideaForm: REPO + "/issues/new?title=Idea%3A%20",
});

// This is intentionally a single unavailable state. The isolated source-dev
// build has no updater; arbitrary GitHub JSON, URLs, unsigned binaries, a
// version number or a boolean supplied by a client cannot authorize it.
// The future product must use the real signed native AppUpdater contract.
export const sourceDevUpdatePolicy = Object.freeze({
  state: "unavailable-source-dev",
  canCheck: false,
  canDownload: false,
  canInstall: false,
  currentVersionVerified: false,
  manualNavigation: "releases",
});
export const dismissalKey = "yume.preview.star-reminder.dismissed";

export function getProjectLink(kind) {
  return typeof kind === "string" && Object.hasOwn(projectLinks, kind)
    ? projectLinks[kind] : null;
}

export function shouldShowStarReminder(storage) {
  try {
    return storage?.getItem(dismissalKey) !== "1";
  } catch {
    return true;
  }
}
export function dismissStarReminder(storage) {
  try {
    storage?.setItem(dismissalKey, "1");
  } catch {
    // Caller still dismisses for the current page. No external storage.
  }
}
