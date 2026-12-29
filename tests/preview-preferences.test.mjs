// SPDX-License-Identifier: MPL-2.0
import test from "node:test";
import assert from "node:assert/strict";
import {wallpaperFor, initialPreviewPreferences, changePreviewPreference} from "../core/preview-preferences.mjs";

test("finite wallpaper choices contain only the two bundled names or off", () => {
  assert.equal(wallpaperFor("sunset").file, "sunset.webp");
  assert.equal(wallpaperFor("rain").file, "rain.webp");
  for (const invalid of ["https://example.invalid/image.webp", "../other.webp", "constructor", "__proto__", null, undefined, {}, []]) {
    assert.deepEqual(wallpaperFor(invalid), wallpaperFor("off"));
  }
});
test("off persists across palette and motion changes; explicit reenable", () => {
  let state = changePreviewPreference(initialPreviewPreferences, "wallpaper", "off");
  state = changePreviewPreference(state, "palette", "rain");
  state = changePreviewPreference(state, "motion", "jelly");
  assert.deepEqual(state, {palette:"rain", wallpaper:"off", motion:"jelly"});
  state = changePreviewPreference(state, "wallpaper", "sunset");
  assert.equal(state.wallpaper, "sunset");
  state = changePreviewPreference(state, "palette", "neutral");
  assert.equal(state.wallpaper, "off");
  state = changePreviewPreference(state, "wallpaper", "rain");
  assert.deepEqual(state, {palette:"neutral", wallpaper:"rain", motion:"jelly"});
});
test("unknown values do not mutate good state; malformed state fails closed", () => {
  for (const pair of [["palette", "bad"], ["motion", "rapid"], ["wallpaper", "https://example.invalid/a"], ["bogus","sunset"]]) {
    assert.equal(changePreviewPreference(initialPreviewPreferences, ...pair), initialPreviewPreferences);
  }
  assert.deepEqual(changePreviewPreference({palette:"sakura", wallpaper:"remote", motion:"soft"}, "wallpaper","rain"),
    {palette:"neutral", wallpaper:"off", motion:"off"});
});
