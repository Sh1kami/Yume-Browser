# QA — первый checkpoint (29.12.2026)

**Фактические результаты, не будущие обещания:**
- Node.js 24.24.0, шесть из шести (strict finite themes, limits/hash/decoder metadata, no unsafe executable fields, single visible owner, native-state-unknown/pinned/protected tab skip, palette text contrast ≥4.5), без npm зависимостей.
- Exact upstream tag/commit/tree/version и три исходных Git blob независимым чтением. `native/patch-manifest.json` содержит точные base и patched SHA, новый четвёртый файл. Patch SHA-256 `9515a4e0fba56c8e463f969ec4cf561aff49d2fb66dd3f50ead44ab53c4fe755`. Успешные `git apply --check`, применение и reverse-check в изолированном наборе исходных файлов.
- Действительная локальная HTTP-точка входа дизайн-превью `/preview/`, Chromium 158.0.8127.0 с запрошенным sandbox. Пять ширин (360,430,768,1440,1920), 7 палитр, клавиатурная активация дождливой темы, motion off, reduced motion, FAQ. 0 page errors и 0 внешних запросов. Desktop/mobile screenshots сохранены отдельно; это preview, не native Yume. См. `preview-qa.json`.
- Нет full upstream checkout; не выполнены Gecko/Windows compile, native screenshot, installer, real extensions test, browser process-memory benchmark, live decoder, native tab discard, signing/updates, реальная проверка профилей или Windows accessibility. Не подтверждено ни одного потребительского утверждения о производительности. Никакой установки или модификации компьютера пользователя. `benchmark-template.csv` — пустая схема измерений без выдуманных чисел.

Перед первым настоящим релизом нужны все native gates из BUILD-WINDOWS и ARCHITECTURE, актуальные security patches и отдельная независимая проверка безопасности и лицензий. Preview не публиковалось, сайт не развёртывался.

## Stage 2 addition

12/12 Python source/config synthetic tests PASS. Stage2 patch SHA-256 `61e75f141510a1d0914aeb9906f24c7f59014889526ebe6f0094eb3b3bea1bf0`, exact four source blobs and upstream Git modes inspected. Both patches verified together using a tiny independent Git fixture assembled from seven exact upstream blobs, not the full source tree; eight output hashes and index paths PASS. The production CLI refuses synthetic tree; no fake upstream verification. Configure AST syntax only, no real mach configure/build/runtime. See `stage2-fragment-qa.json` and `STAGE2-IDENTITY.md`. Stage1 static preview unchanged, 6/6 Node retest PASS. Native updater release path deliberately absent; no release/user-machine changes.

## Stage 3 addition

Two immutable local artwork files (same verified original Website WebPs) + dedicated finite local controls and guarded native resource packaging. Three source patches + 2 binary additions preflight/applied as one to eight exact official base source blobs in a small independent synthetic Git tree, 11 output blobs and SHA256/index paths PASS; full upstream remains absent and production CLI rejects the synthetic tree. 18 Python and 10 Node tests PASS; actual local HTTP preview entrypoint, CSP, both asset bytes/MIME and real controller exercised with DOM doubles, not a browser. No new Chromium render run due shared low-disk/QA priority. No source/native build/runtime/real picker or security/extension performance proof. [Stage 3](STAGE3-WALLPAPERS.md).

## Stage 4 addition

22 Python + 15 Node tests PASS. New About/support local HTTP/DOM-double controller and native authored About guard mock tests, immutable update-unavailable policy, finite explicit GitHub form URLs and local-only trusted star dismissal. Added XUL block XML parses, JS syntax and source apply/reverse PASS. Full four source patch series + two locked binary assets preflight/applied together to 11 official source blobs in independent synthetic fixture, 14 output hashes/index paths PASS, production CLI rejects fixture. Stage2/3 plans/tools preserved, native updater/security untouched. No actual native About runtime, web external action, signed update check, user PC, Pages or release change. [Stage 4](STAGE4-ABOUT-SUPPORT.md).

The preceding exact source checkpoint 96af3b99ca1fd703a0dccabbc01278c0687d13db local design-preview was rendered in sandboxed Chromium 158.0.8127.0 (1440px desktop sunset/rain, About and 430px mobile), exercised real scene, palette, off and dismiss controls, with no external requests or page/HTTP errors. These are actual design-preview captures, not Gecko runtime or proof of the new link text. Yume Pages is verified at https://sh1kami.github.io/Yume-Browser/.
