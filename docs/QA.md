# QA — первый checkpoint (29.12.2026)

**Фактические результаты, не будущие обещания:**
- Node.js 24.24.0, шесть из шести (strict finite themes, limits/hash/decoder metadata, no unsafe executable fields, single visible owner, native-state-unknown/pinned/protected tab skip, palette text contrast ≥4.5), без npm зависимостей.
- Exact upstream tag/commit/tree/version и три исходных Git blob независимым чтением. `native/patch-manifest.json` содержит точные base и patched SHA, новый четвёртый файл. Patch SHA-256 `9515a4e0fba56c8e463f969ec4cf561aff49d2fb66dd3f50ead44ab53c4fe755`. Успешные `git apply --check`, применение и reverse-check в изолированном наборе исходных файлов.
- Действительная локальная HTTP-точка входа дизайн-превью `/preview/`, Chromium 158.0.8127.0 с запрошенным sandbox. Пять ширин (360,430,768,1440,1920), 7 палитр, клавиатурная активация дождливой темы, motion off, reduced motion, FAQ. 0 page errors и 0 внешних запросов. Desktop/mobile screenshots сохранены отдельно; это preview, не native Yume. См. `preview-qa.json`.
- Нет full upstream checkout; не выполнены Gecko/Windows compile, native screenshot, installer, real extensions test, browser process-memory benchmark, live decoder, native tab discard, signing/updates, реальная проверка профилей или Windows accessibility. Не подтверждено ни одного потребительского утверждения о производительности. Никакой установки или модификации компьютера пользователя. `benchmark-template.csv` — пустая схема измерений без выдуманных чисел.

Перед первым настоящим релизом нужны все native gates из BUILD-WINDOWS и ARCHITECTURE, актуальные security patches и отдельная независимая проверка безопасности и лицензий. Preview не публиковалось, сайт не развёртывался.

## Stage 2 addition

12/12 Python source/config synthetic tests PASS. Stage2 patch SHA-256 `61e75f141510a1d0914aeb9906f24c7f59014889526ebe6f0094eb3b3bea1bf0`, exact four source blobs and upstream Git modes inspected. Both patches verified together using a tiny independent Git fixture assembled from seven exact upstream blobs, not the full source tree; eight output hashes and index paths PASS. The production CLI refuses synthetic tree; no fake upstream verification. Configure AST syntax only, no real mach configure/build/runtime. See `stage2-fragment-qa.json` and `STAGE2-IDENTITY.md`. Stage1 static preview unchanged, 6/6 Node retest PASS. Native updater release path deliberately absent; no release/user-machine changes.
