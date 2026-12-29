/* Original Yume source, MPL-2.0. Pure manifest preflight; not a downloader,
 * signature verifier, decoder, filesystem extractor or privileged API. */
const MiB = 1024 * 1024;
const paletteKeys = ["chrome", "toolbar", "tab", "accent", "text", "muted", "sky", "horizon"];
const formats = Object.freeze({
  "image/png": "png", "image/jpeg": "jpg", "image/webp": "webp",
  "video/webm": "webm", "video/mp4": "mp4",
});
const fail = field => { throw new TypeError("Invalid theme manifest: " + field); };
const exact = (v, keys, field) => {
  if (!v || Object.getPrototypeOf(v) !== Object.prototype ||
      Object.keys(v).length !== keys.length || !keys.every(k => Object.hasOwn(v, k))) fail(field);
};
const bounded = (v, min, max) => Number.isSafeInteger(v) && v >= min && v <= max;
function descriptor(v, video) {
  const keys = ["file", "mime", "bytes", "sha256", "width", "height", ...(video ? ["durationMs", "fps", "audio"] : [])];
  exact(v, keys, "asset fields");
  const extension = typeof v.mime === "string" && Object.hasOwn(formats, v.mime) ? formats[v.mime] : null;
  if (!extension || video !== v.mime.startsWith("video/") ||
      typeof v.file !== "string" || !/^[a-z0-9][a-z0-9-]{0,47}\.[a-z0-9]{2,5}$/.test(v.file) ||
      !(v.file.endsWith("." + extension) || v.mime === "image/jpeg" && v.file.endsWith(".jpeg"))) fail("asset name or MIME");
  if (!bounded(v.bytes, 1, (video ? 35 : 8) * MiB) || typeof v.sha256 !== "string" || !/^[0-9a-f]{64}$/.test(v.sha256) ||
      !bounded(v.width, 1, 2560) || !bounded(v.height, 1, 1600) || v.width * v.height > 4096000) fail("asset limits");
  if (video && (!bounded(v.durationMs, 250, 20000) || !bounded(v.fps, 1, 30) || v.audio !== false)) fail("motion limits");
  return Object.freeze({ ...v });
}
export function parseThemeManifest(jsonText) {
  if (typeof jsonText !== "string" || jsonText.length > 16384 || new TextEncoder().encode(jsonText).byteLength > 16384) fail("manifest size");
  let v; try { v = JSON.parse(jsonText); } catch { fail("JSON"); }
  exact(v, ["schemaVersion", "id", "name", "palette", "poster", "scene"], "manifest fields");
  if (v.schemaVersion !== 1 || typeof v.id !== "string" || !/^[a-z][a-z0-9-]{1,47}$/.test(v.id) ||
      typeof v.name !== "string" || v.name.trim() !== v.name || v.name.length < 1 || v.name.length > 80 ||
      /[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/u.test(v.name)) fail("theme identity");
  exact(v.palette, paletteKeys, "palette fields");
  for (const k of paletteKeys) if (typeof v.palette[k] !== "string" || !/^#[0-9a-fA-F]{6}$/.test(v.palette[k])) fail("palette color");
  const luminance = h => h.slice(1).match(/../g).map(x => parseInt(x, 16) / 255)
    .map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4)
    .reduce((sum, x, i) => sum + x * [.2126, .7152, .0722][i], 0);
  for (const fg of ["text", "muted"]) for (const bg of ["chrome", "toolbar", "tab"]) {
    const values = [luminance(v.palette[fg]), luminance(v.palette[bg])].sort((a,b) => b-a);
    if ((values[0]+.05)/(values[1]+.05) < 4.5) fail("text contrast");
  }
  const poster = descriptor(v.poster, false);
  const scene = v.scene === null ? null : descriptor(v.scene, true);
  if (scene && scene.file === poster.file) fail("duplicate asset");
  return Object.freeze({ schemaVersion: 1, id: v.id, name: v.name, palette: Object.freeze({ ...v.palette }), poster, scene });
}
export async function verifyAssetBytes(asset, bytes) {
  const checked = descriptor(asset, typeof asset?.mime === "string" && asset.mime.startsWith("video/"));
  if (!(bytes instanceof Uint8Array) || bytes.byteLength !== checked.bytes) return false;
  const actual = new Uint8Array(await globalThis.crypto.subtle.digest("SHA-256", bytes));
  return Array.from(actual, b => b.toString(16).padStart(2, "0")).join("") === checked.sha256;
}
// Must be supplied ONLY by a trusted bounded media decoder. Manifest validation
// and hash checks do not prove that decoding is safe or even that MIME is true.
export function decodedAssetMatches(asset, decoded) {
  const a = descriptor(asset, typeof asset?.mime === "string" && asset.mime.startsWith("video/"));
  if (!decoded || decoded.mime !== a.mime || decoded.width !== a.width || decoded.height !== a.height) return false;
  if (a.mime.startsWith("image/")) return decoded.animated === false;
  return Number.isFinite(decoded.durationMs) && decoded.durationMs > 0 &&
    Math.abs(decoded.durationMs - a.durationMs) <= 100 && decoded.durationMs <= 20000 &&
    Number.isFinite(decoded.fps) && decoded.fps > 0 && decoded.fps <= a.fps && decoded.audioTracks === 0;
}
