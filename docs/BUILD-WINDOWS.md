# Реальная сборка — следующая рабочая среда, Stage 2

Текущий checkpoint на облачной машине с ограниченным диском не содержит полного Firefox. Windows-геометрия, Gecko CSS parsing, mach configure/build, engine runtime и установка **не проверялись**. Не выполнять на занятом компьютере пользователя. Нужна выделенная Windows 11 x64 VM/runner: по [официальному руководству](https://firefox-source-docs.mozilla.org/setup/windows_build.html) минимум 40 GB свободно, RAM 8 GB рекомендуются; для двух независимых checkout/сборок/инструментов выделить существенно больше (предпочтительно 100–150 GB или больше при необходимости), ≥16 GB RAM.

1. Сверить актуальный стабильный патч-релиз и [security advisories](https://www.mozilla.org/en-US/security/advisories/). Если база устарела, обновить pin, заново проверить точные blobs, flags и rebase всех используемых патчей **до** native build. Официальный каталог релиза публикует SHA256SUMS и подпись; если использовать архив, отдельно проверить доверенный Mozilla release key, detached signature и SHA256. Архив ещё не проверен. Не брать чужой готовый форк или бинарник.
2. Установить официальный MozillaBuild и зависимости по официальному Windows build guide, использовать MozillaBuild shell. Не отключать антивирус/системные защиты или sandbox; только отдельная VM без реальных Firefox-профилей, ключей, логинов, Mozilla Maintenance Service, рабочих приложений. Снимок VM до testing. Не тестировать на персональном компьютере. 

## Baseline (отдельный от dev checkout)

Команды подготовлены по точному upstream и официальному toolchain, на Windows пока не запускались. В MozillaBuild shell:

```sh
git -c core.autocrlf=false clone --depth 1 --single-branch --branch FIREFOX_162_0_2_RELEASE https://github.com/mozilla-firefox/firefox.git yume-upstream-baseline
cd yume-upstream-baseline
git rev-parse HEAD
git rev-parse HEAD^{tree}
```

Сверить ровно `240969af5975604545e2a230c17bcb3868808f45` / `3dbfa9cc645e6f7b76c5c32677b0ea838a96f5c0` и чистый working tree. Несовпадение → остановиться. На устаревшей версии не запускать тесты с публичным интернетом. 

```sh
./mach bootstrap
```

Выбрать обычный full desktop build (не artifact-only), изучить запрашиваемые зависимости. Базовый локальный `mozconfig` в **baseline** checkout:

```sh
ac_add_options --enable-project=browser
mk_add_options MOZ_OBJDIR=@TOPSRCDIR@/obj-yume-baseline
```

```sh
./mach build
./mach run --help
```

Проверить baseline только в отдельном offline throwaway profile; не использовать как настоящий Firefox release. Никаких installation/default browser/background service операций. Не переносить baseline профиль или Windows registry к Yume.

## Чистый отдельный dev checkout

Сделать новый отдельный pinned checkout (не использовать baseline checkout с objdirs, ignored files и настройками; не делать linked/sparse/shared checkout). `git -c core.autocrlf=false clone` как выше, но каталог `yume-upstream-dev`. Исходный Yume repo остаётся рядом, не внутри Firefox. Не выполнять на обычном Firefox installation.

В shell из отдельного Yume-Browser репозитория, Python 3.12+:

```sh
python tools/prepare_overlay.py check --checkout /absolute/path/to/yume-upstream-dev
python tools/prepare_overlay.py apply --checkout /absolute/path/to/yume-upstream-dev --confirm-source-dev-only
```

Первый вызов только сверяет, второй строго применяет два патча в index и working tree **только** к exact чистому upstream. Сверяет восемь reviewed paths, SHA и base/patched Git blobs. Не скачивает, не собирает, не запускает и не копирует профили. Не добавляет произвольные файлы. После проверки build/config выполняется отдельно. Если helper отказывает, не делать force/reset на чужом checkout; создать новый чистый одноразовый checkout, проверить pin и причину. 

Использовать exact `native/config/dev-win64.mozconfig`, не менять его флаги. Обязательный configure guard требует Yume identity, Win64 target, own dev update channel, отсутствие Mozilla updater/maintenance/update-agent, official branding/build, unverified updates и unsigned scopes/sideload, сохранение sandbox/signing. Отдельный dev objdir. Не выполнять packaging/installer/release, поэтому updater временно отсутствует только для source-dev; это нельзя распространять. 

```sh
cd /absolute/path/to/yume-upstream-dev
export MOZCONFIG=/absolute/path/to/Yume-Browser/native/config/dev-win64.mozconfig
./mach configure
./mach environment --format=json --verbose --output /absolute/path/to/private-yume-config.json
python /absolute/path/to/Yume-Browser/tools/prepare_overlay.py verify-config --evidence /absolute/path/to/private-yume-config.json
```

Проверка читает data-only verbose JSON, не исполняет `config.status`; не печатает поля конфигурации или произвольные значения. Raw environment JSON может включать локальные пути/env: хранить только в изолированной VM, не коммитить/не передавать; никакие настоящие secrets в этой среде. Matching config ≠ работоспособность native runtime. Только после PASS:

```sh
./mach build
./mach run --help
```

Native testing сначала отрезать внешний интернет после загрузки build-зависимостей; локальные синтетические HTTP-страницы. Точная версия `nsAppRunner.cpp` поддерживает `--profile <path>` и `--new-instance`, а старый `--no-remote` прямо игнорирует (не опираться на него). После фактической проверки, что собран отдельный `yumedev.exe`, запускать **только** со специально созданным пустым каталогом VM и `--new-instance --profile <абсолютный путь>`. Не выбирать Firefox profile. Нативный default-profile path проверить отдельным экспериментом в чистой VM после explicit-profile smoke. Сравнить app vendor/name/profile path в runtime, отсутствие чужих данных/update helper и новых общих OS tasks/registry; остановиться при конфликте.

## Native gates и выход к релизу

- В одноразовом профиле opt-in `browser.yume.appearance.enabled=true` (about:config); default false. Системные high contrast/forced colors, light/dark, сторонние LWT, Windows native accent/Mica, private/popup/minimize/fullscreen, identity и permissions UI/focus/accessibility, scale 100/125/150%, обычные сайты.
- Отдельные EXE paths, roaming/local profile roots, remoting, concurrent Firefox+Yume в synthetic VM; никаких общих обновлений, shortcuts, ProgIDs/AUMID/registry/tasks, native messaging registration или shipping identity без подтверждения.
- Новые собственные brand resources/licensing: нынешний текстовый dev brand всё ещё использует upstream unofficial placeholder icons и Windows installer definitions. Не распространять их; собственная gallery/icons/installer и release service identity review обязательны. 
- Завершить независимую product/update identity и подписанный собственный update channel, security patch policy, rollback test, extension/AMO compatibility и privacy review. Никаких отключений signature checking или sandbox; Fission/TLS/secure browsing остаются upstream. Вновь включить и проверить безопасный обновляемый release build до любой реальной установки. 
- Работа через официальный [build guide](https://firefox-source-docs.mozilla.org/setup/configuring_build_options.html), [branding guide](https://firefox-source-docs.mozilla.org/browser/branding/docs/index.html), [update design principles](https://firefox-source-docs.mozilla.org/toolkit/mozapps/update/docs/DesignPrinciples.html). Частный ручной Windows QA, pinned toolchain, synthetic profile, hashes. Ни workflow, ни CI/deploy/release пока не создавались.

## Optional Stage 3: include the two local Yume posters

Do **not** layer on top of an already applied Stage 2 checkout. Use a new pristine exact pinned checkout (or retain Stage 2 as-is and do not proceed). Replace the two Stage 2 check/apply commands with:

```sh
python /absolute/path/to/Yume-Browser/tools/prepare_wallpapers.py check --checkout /absolute/path/to/yume-upstream-dev
python /absolute/path/to/Yume-Browser/tools/prepare_wallpapers.py apply --checkout /absolute/path/to/yume-upstream-dev --confirm-source-dev-only
```

Everything else (exact Stage 2 mozconfig, configure/evidence verification, build-only-in-dedicated-VM) remains unchanged. Once actually built, verify the resulting resource files without running the browser:

```sh
python /absolute/path/to/Yume-Browser/tools/prepare_wallpapers.py verify-dist --dist-bin /absolute/path/to/yume-upstream-dev/obj-yume-source-dev/dist/bin
```

Expected local files under `dist/bin/yume/wallpapers/`: `yume-sunset.webp`, `yume-rain.webp`. This verifies bytes only, not an installer, actual display or Firefox runtime. Later, in the isolated **normal** throwaway profile, use the stock newtab customization "Wallpapers / Upload image" picker (if exposed) to choose one of those exact files. Nothing imports automatically. Native feature availability may depend on upstream state/configuration; if the picker is not present, stop for native review, do not force hidden flags, bypass permissions, adjust RemoteSettings or alter telemetry. This isolated experiment is not a usable or distributeable browser.

## Optional Stage 4: add the source-dev About panel

Same fresh exact pinned Windows source checkout and security/build gates. Rather than Stage2 or Stage3 apply, use the cumulative Stage4 alternative:

```sh
python /absolute/path/to/Yume-Browser/tools/prepare_about.py check --checkout /absolute/path/to/yume-upstream-dev
python /absolute/path/to/Yume-Browser/tools/prepare_about.py apply --checkout /absolute/path/to/yume-upstream-dev --confirm-source-dev-only
```

Four exact text patches and two binary additions are staged together. Do not apply to any already patched/dirty checkout. Next exact Stage2 mozconfig + separate configure evidence + native build, then optional Stage4 `verify-dist --dist-bin ...` (only checks local wallpaper bytes).

Only the future disposable offline VM can verify the real Help → About Yume dialog, compact layout at varied Windows DPI/small viewport, Fluent fallback, keyboard focus and link behavior. About shows "updates unavailable in source-dev", never claims "up-to-date". Buttons open the fixed verified Yume Pages URL or fixed GitHub web pages only by direct user choice; do not test with real accounts or submit actual feedback, stars, downloads or update checks from the offline VM. Local preference dismissal must work without credentials; official Firefox release notes are hidden only in exact dev dialog, upstream license/credits and actual native updater path retained. No installer/distribution, product release or automatic update enabled.
