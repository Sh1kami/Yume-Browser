// SPDX-License-Identifier: MPL-2.0
// Local design-preview controls only. No I/O, native pref, path, or decoder.
import {palettes} from "../design/palettes.mjs";

export const wallpapers = Object.freeze({
  sunset: Object.freeze({id: "sunset", name: "Сакура на закате", file: "sunset.webp"}),
  rain: Object.freeze({id: "rain", name: "Дождливое окно", file: "rain.webp"}),
  off: Object.freeze({id: "off", name: "Без обоев", file: null}),
});
const paletteIds = new Set(palettes.map(p => p.id));
const motions = new Set(["off", "soft", "jelly"]);
export const initialPreviewPreferences = Object.freeze({
  palette: "sakura",
  wallpaper: "sunset",
  motion: "soft",
});
export function wallpaperFor(id) {
  // Invalid or unrecognized scene is always no image, never a URL or path.
  return typeof id === "string" && Object.hasOwn(wallpapers, id)
    ? wallpapers[id] : wallpapers.off;
}
export function changePreviewPreference(state, kind, value) {
  if (!state || !paletteIds.has(state.palette) ||
      wallpaperFor(state.wallpaper).id !== state.wallpaper || !motions.has(state.motion)) {
    return Object.freeze({palette: "neutral", wallpaper: "off", motion: "off"});
  }
  if (kind === "palette" && paletteIds.has(value)) {
    // Color selection never reenables an explicitly disabled scene. Neutral
    // starts with no wallpaper; the independent control may reenable it.
    return Object.freeze({...state, palette: value,
      wallpaper: value === "neutral" ? "off" : state.wallpaper});
  }
  if (kind === "wallpaper" && wallpaperFor(value).id === value) {
    return Object.freeze({...state, wallpaper: value});
  }
  if (kind === "motion" && motions.has(value)) {
    return Object.freeze({...state, motion: value});
  }
  return state;
}
