# Yume Stage 2: source-dev identity, не production identity

## Что установлено в точном source

Upstream Firefox 162.0.2, commit `240969af5975604545e2a230c17bcb3868808f45`, tree `3dbfa9cc645e6f7b76c5c32677b0ea838a96f5c0`. [Pinned browser config](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/browser/moz.configure), [toolkit config](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/toolkit/moz.configure), [project_flag implementation](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/build/moz.configure/util.configure), [XRE profile path](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/toolkit/xre/nsXREDirProvider.cpp), [app-name](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/js/moz.configure), [update flags](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/build/moz.configure/update-programs.configure), [native CLI](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/toolkit/xre/nsAppRunner.cpp), [mach environment JSON](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/python/mozbuild/mozbuild/mach_commands.py).

Vendor/Profile are project_flags (only implied origin), not arbitrary mozconfig env values. Windows XRE profile path uses explicit Profile first, then vendor/name fallback. Stage2 modifies the actual browser configure project flags and branding text. The verified source-level contract is:

| Field | Development candidate |
|---|---|
| Vendor | Yume |
| Explicit relative profile namespace | YumeBrowserDev |
| Basename | YumeDev |
| Executable name | yumedev |
| Remoting | yumedev-source |
| Display | Yume Dev |
| Channel | yume-source-dev (not Mozilla release/beta/nightly) |
| Unofficial resource directory | browser/branding/unofficial, **development placeholders** |

The underlying Firefox Gecko application compatibility UUID is intentionally retained for this restricted development experiment; it may affect AMO, service and extension semantics. This is **not** a completed independent OS/service/application identity; do not use it as proof of release isolation. Native profile path, actual executable, AMO and simultaneous app behavior need real VM tests. Do not change UUID blindly to make tests green or impersonate official Mozilla services.

The development configure guard denies non-Win64, wrong identity/branding/channel, official Mozilla build/branding, updater, maintenance/update agent, unverified update mode, unsigned app/system addon scopes, sideloading, disabled add-on signing or disabled sandbox. Exact mozconfig only. `MOZ_VERIFY_MAR_SIGNATURE` must remain enabled in post-config evidence. No production updater here: temporarily not built in this **non-distributable source-dev** mode to avoid shared Mozilla update and keys, not a feature for users. Signed and timely Yume updates are mandatory for any distribution. No change to telemetry settings, collection prefs, TLS, trust roots, Safe Browsing, WebExtensions security or normal website policy. No keys, service endpoints, account data or remote configs were added.

## Boundaries

- Text development branding does not replace all binary icons, installer resources, Windows registration strings or branding/legal assets. Exact upstream unofficial asset package still used as placeholder. Installer, update service, registry, default-browser registration and scheduled jobs are prohibited for this dev stage. Native shell source still has Firefox-related ProgIDs, installer telemetry names, toast/AUMID, native helpers and WinRT namespaces. They require a separate reviewed product-identity patch and real side-by-side synthetic VM tests. Do not run in a machine with real Firefox profiles/tasks or perform OS registration. Do not change telemetry collection/upload policy to achieve isolation; release privacy and service-contract review must settle independent identifiers and user controls.
- Foreign import and `--profile` allow explicit path by upstream design; neither source-dev guard nor distinct default namespace is a general read barrier. Do not feed real browser profiles. Native migration, explicit consent and rollback require dedicated review.
- `upstream-lock.json`, `native/overlay-plan.json`, two hash manifests, and `tools/prepare_overlay.py` pin the exact source. Script refuses dirty/ignored files, linked/sparse/shared worktree or hidden assume-unchanged/skip-worktree entries, unexpected paths/metadata, path links, duplicate JSON fields, wrong blobs. Check is offline and does not mutate; apply stages the two explicit source patches only after full preflight/confirmation, then verifies exact patches' base/end digest and index paths. It never resets/downloads/runs configuration or browser. Do not treat it as a sandbox against a hostile administrator or a signature for an untrusted Git repo/overlay; use trusted exact source from official upstream, separate disposable checkout and no concurrent editing.
- Config checker consumes data from `mach environment --format=json --verbose` (verified source output shape). It checks expected finite identity/config values and flags, not provenance. Synthetic JSON passes intentionally for tests; not native runtime attestation. No raw local env, profile, credentials, tokens are recorded or uploaded.
- Version pin must be revisited against Firefox security releases before build/launch. No published build without signed own updater, update tamper/rollback testing, resources/license review, browser security and actual extension compatibility/perf/UX results. Full checkout, configure and compilation not yet performed.

## QA

Exact 4 new patch targets' upstream blob IDs and 100644 modes independently inspected from official Git tree. Both native patches preflight and stage together on a small synthetic Git repository built from the exact seven upstream source files plus version marker, all eight result hashes and staged paths verified. Real production CLI refuses the synthetic commit/tree. Python configure syntax AST parses; actual configure semantics/toolchain remain untested. 12/12 synthetic Python tests (including config deny cases, missing sandbox/signature, update flags, index hiding, root/dirty/ignored/link paths, wrong pin, hash/path tamper, successful check/apply), 6/6 previous pure Node policy tests. `docs/stage2-fragment-qa.json` records precise scope.
