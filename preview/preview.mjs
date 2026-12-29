import { palettes } from "../design/palettes.mjs";
import { changePreviewPreference, initialPreviewPreferences, wallpaperFor } from "../core/preview-preferences.mjs";
const root = document.documentElement;
const target = document.getElementById("motion-target");
const star = target.querySelector("img");
const cards = document.getElementById("theme-cards");
const label = document.getElementById("theme-label");
const status = document.getElementById("announcement");
const sceneImages = [document.getElementById("hero-wallpaper"), document.getElementById("newtab-wallpaper")];
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const forced = matchMedia("(forced-colors: active)");
let state = initialPreviewPreferences;
const reset = () => {
  star.style.setProperty("--x", "0px");
  star.style.setProperty("--y", "0px");
  star.style.setProperty("--scale", "1");
};
function pressed(selector, key, value) {
  for (const button of document.querySelectorAll(selector)) {
    button.setAttribute("aria-pressed", String(button.dataset[key] === value));
  }
}
function render() {
  const palette = palettes.find(p => p.id === state.palette);
  // The state module only emits a finite palette from the bundled data.
  root.dataset.theme = palette.id;
  for (const key of ["chrome", "toolbar", "tab", "accent", "text", "muted", "sky", "horizon"]) {
    root.style.setProperty("--" + key, palette[key]);
  }
  pressed("[data-theme-id]", "themeId", state.palette);
  const chosen = wallpaperFor(state.wallpaper);
  const scene = forced.matches ? wallpaperFor("off") : chosen;
  root.dataset.wallpaper = scene.id;
  for (const image of sceneImages) {
    if (scene.file === null) {
      image.hidden = true;
      image.removeAttribute("src");
    } else {
      // Only the two literal filenames from wallpaperFor() are eligible.
      // No URL from settings/text/storage, no fetch or remote artwork.
      const url = new URL("../design/wallpapers/" + scene.file, import.meta.url).href;
      if (image.src !== url) image.setAttribute("src", url);
      image.hidden = false;
    }
  }
  pressed("button[data-wallpaper]", "wallpaper", chosen.id);
  label.textContent = forced.matches && chosen.id !== "off" ? "Обои скрыты: контраст" : scene.name;
  root.dataset.motion = state.motion;
  pressed("button[data-motion]", "motion", state.motion);
  reset();
}
function choose(kind, value) {
  state = changePreviewPreference(state, kind, value);
  render();
  status.textContent = "Палитра: " + palettes.find(p => p.id === state.palette).name +
    ". Обои: " + wallpaperFor(state.wallpaper).name +
    (forced.matches && state.wallpaper !== "off" ? " (скрыты в режиме высокого контраста)." : ".");
}
for (const p of palettes) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "theme-card";
  button.dataset.themeId = p.id;
  button.setAttribute("aria-pressed", "false");
  const swatch = document.createElement("span");
  swatch.className = "swatches";
  swatch.style.setProperty("--sample-sky", p.sky);
  swatch.style.setProperty("--sample-horizon", p.horizon);
  swatch.style.setProperty("--sample-accent", p.accent);
  swatch.setAttribute("aria-hidden", "true");
  const name = document.createElement("strong");
  name.textContent = p.name;
  const hint = document.createElement("span");
  hint.textContent = p.id === "neutral" ? "Палитра · без обоев" : "Палитра · отдельно от сцены";
  button.append(swatch, name, hint);
  button.addEventListener("click", () => choose("palette", p.id));
  cards.append(button);
}
for (const button of document.querySelectorAll("button[data-wallpaper]")) {
  button.disabled = false;
  button.addEventListener("click", () => choose("wallpaper", button.dataset.wallpaper));
}
for (const button of document.querySelectorAll("button[data-motion]")) {
  button.disabled = false;
  button.addEventListener("click", () => {
    choose("motion", button.dataset.motion);
    status.textContent = "Движение: " + button.textContent;
  });
}
function canMove(event) {
  return !document.hidden && !reduced.matches && !forced.matches &&
    state.motion !== "off" && event.pointerType !== "touch";
}
target.addEventListener("pointermove", event => {
  if (!canMove(event)) return;
  const rect = target.getBoundingClientRect();
  const x = (event.clientX - rect.left - rect.width / 2) / Math.max(rect.width, 1) * 10;
  const y = (event.clientY - rect.top - rect.height / 2) / Math.max(rect.height, 1) * 10;
  star.style.setProperty("--x", Math.max(-6, Math.min(6, x)) + "px");
  star.style.setProperty("--y", Math.max(-6, Math.min(6, y)) + "px");
}, {passive: true});
target.addEventListener("pointerleave", reset);
target.addEventListener("pointerdown", event => { if (canMove(event)) star.style.setProperty("--scale", ".94"); });
target.addEventListener("pointerup", reset);
target.addEventListener("pointercancel", reset);
document.addEventListener("visibilitychange", () => { if (document.hidden) reset(); });
reduced.addEventListener("change", reset);
forced.addEventListener("change", render);
render();
