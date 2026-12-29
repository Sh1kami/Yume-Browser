/* Original Yume source, MPL-2.0. Pure fail-closed policy. No timers, page
 * inspection, privileged browser calls, decoder, tab-discard or network. */
const positive = ["internalNewTab", "activeTab", "selectedWindow", "windowFocused", "windowVisible", "screenUnlocked", "hasValidatedScene"];
export function canPlayWallpaper(s) {
  return !!s && positive.every(k => s[k] === true) && s.privateWindow === false &&
    ["soft", "jelly"].includes(s.motion) &&
    (s.reducedMotion === false || s.reducedMotion === true && s.allowReducedMotion === true) &&
    (s.onBattery === false || s.onBattery === true && s.allowBatteryMotion === true);
}
// An ambiguous active-window/tab signal yields no decoder lease at all.
// Real Gecko adapter must stop/unload/release the old decoder BEFORE starting
// the new one, and revoke on tab/window/pagehide/lock/motion/battery changes.
export function selectWallpaperOwner(candidates) {
  if (!Array.isArray(candidates) || candidates.length > 1000) return null;
  const eligible = candidates.filter(canPlayWallpaper);
  if (eligible.length !== 1 || typeof eligible[0].id !== "string" || !eligible[0].id) return null;
  return eligible[0].id;
}
const protections = ["selected", "privateWindow", "audible", "playingMedia", "recording",
  "webRTC", "pictureInPicture", "loading", "activeTransfer", "unsavedForm", "siteExcluded", "alreadyDiscarded"];
export function tabSleepDecision(tab, settings, nowMs) {
  if (!settings || !["balanced", "maximum"].includes(settings.mode)) return { eligible: false, reason: "off" };
  const idleMs = settings.idleMs ?? (settings.mode === "balanced" ? 30 * 60000 : 10 * 60000);
  if (!Number.isSafeInteger(idleMs) || idleMs < 5 * 60000 || idleMs > 24 * 3600000) return { eligible: false, reason: "invalid-timer" };
  if (!tab || tab.nativeDiscardable !== true || tab.snapshotCurrent !== true || tab.connected !== true) return { eligible: false, reason: "unknown-native-state" };
  for (const key of protections) if (tab[key] !== false) return { eligible: false, reason: key };
  if (tab.pinned !== false && !(tab.pinned === true && settings.includePinned === true)) return { eligible: false, reason: "pinned-or-unknown" };
  if (!Number.isSafeInteger(nowMs) || !Number.isSafeInteger(tab.lastActiveMs) || tab.lastActiveMs < 0 || tab.lastActiveMs > nowMs) return { eligible: false, reason: "unknown-clock" };
  return nowMs - tab.lastActiveMs >= idleMs ? { eligible: true, reason: "idle" } : { eligible: false, reason: "recent" };
}
