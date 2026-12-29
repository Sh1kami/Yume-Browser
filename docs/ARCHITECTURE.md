# Архитектура Yume: настоящий Gecko, не оболочка WebView

## Границы

Пин upstream находится в `upstream-lock.json`. Исходный браузер собирается штатным mach toolchain Mozilla. Не переписываем сеть, TLS, sandbox, Site Isolation/Fission, WebRTC, URL bar security UI, permissions, password manager, историю, Places, Downloads, AddonManager, SearchService, SessionStore, Remote Settings, защиту от вредоносных сайтов и native WebExtensions. Не отключаем подписи расширений или служебные проверки ради совместимости. Любая изменённая служебная конфигурация требует отдельного security review. Никаких встроенных ключей Mozilla и имитации доверенного официального канала. Надёжность upstream security updates является обязательным блокером для дистрибуции.

`native/patches/0001-yume-native-chrome-palette.patch` меняет только четыре файла:
- `browser/themes/windows/browser.css` и `jar.mn`: импорт/упаковка дополнительной таблицы стилей;
- `browser/app/profile/firefox.js`: opt-in pref, default false;
- новая `browser/themes/windows/yume-chrome.css`: спокойная палитра существующего navigator-toolbox, без изменения hitbox, геометрии или доверенного UI; ограничена обычным тёмным окном со штатной темой и без конфликтующих native effects/forced colors.

Это первый нативный шаг. Не подменять его HTML-эмулятором: native layout/URL bar остаются браузерными. На Windows возможны штатные режимы, где палитра намеренно не активируется. Все такие состояния нужны в native QA.

## Слои следующей реализации

1. **Chrome/native**: реальные существующие вкладки/ввод/адресная строка, подсказки, загрузки, закладки, fullscreen и диалоги. Yume CSS и native preferences минимальны, поведение и доступность штатные. Tab overview — native thumbnails on demand, никогда не будит выгруженные вкладки и не переносит приватные миниатюры в обычное окно.
2. **Внутренняя новая вкладка**: адаптация штатной безопасной about:newtab; не добавляем новые привилегии URL/redirector. Только локально упакованный UI и ограниченные данные. Если понадобится actor, узкая схема сообщений и проверка конкретного internal origin, типа окна и данных. Никаких remote HTML/JS/CSS или системного principal для сцен. Обычные сайты, PDF, extension pages, permissions, history и адресная строка не перекрашиваются. Пользователь вправе выбрать новую вкладку расширения штатным способом.
3. **Пакеты тем**: finite data-only schema, безопасное имя, ограниченные размеры и MIME; `core/theme-manifest.mjs` проверяет метаданные/байты. Это preflight, НЕ извлекатель архива, декодер, подпись или скачиватель. До внешних пакетов обязательно reject duplicate JSON keys, каноническая подпись, проверка доверия, лимиты на архив/декомпрессию/пиксели, безопасный изолированный декодер и rollback. Встроенные постеры локальные; видео без аудио, ≤20s и 30fps, лимит 2560×1600/35MiB; reduced-motion и батарея выключают движение по умолчанию. Дизайн-лаборатория использует 7 палитр, но не притворяется видеотемой.
4. **Жизненный цикл обоев**: `core/lifecycle.mjs` определяет только решение, без real Gecko API. Активная видимая обычная внутренняя вкладка выбранного окна получает единственный декодер. Unknown/screen lock/background/private/reduced-motion/батарея → постер. Нативный adapter обязан сначала остановить и выгрузить старый декодер, затем начать новый, отказаться от GPU resources/буферов после ухода, отзывать lease на pagehide/tab/window/lock и при смене настроек. Нет постоянной фоновой анимации/декодера.
5. **Сон вкладок**: штатный `browser/components/tabbrowser/TabUnloader.sys.mjs`; сохраняем native memory-pressure handling. Новый дополнительный таймер (off / balanced / maximum) может предложить native discard только по актуальному достоверному снимку. Unknown любого сигнала = skip. Защита выбранной/приватной/закреплённой вкладки (pinned по умолчанию), media, recording, WebRTC, PiP, загрузки, transfer, несохранённых форм, site exclusions. Native adapters для этих сигналов ещё не подтверждены; если нельзя надёжно проверить, не добавлять таймер для этой вкладки. Не подменяем процесс/контент/браузерную безопасность. Никаких скрытых обходов сайта.
6. **Обновления**: отдельная продуктовая identity, приватный источник и подписанный собственный MAR + проверка подписей до применения. Не направлять изменённый браузер в Firefox-канал как официальную сборку. Branding, profile, app/remoting/AUMID/registration/installer namespace и совместимость AMO проверяются вместе; не менять произвольно внутренний app UUID. Безопасный штатный откат, чистая установка и обновление с сохранением только своего профиля.

## Референсы → текущий уровень

| Экран из пользовательского кита | Что есть / осталось |
|---|---|
| Стартовая вкладка | Векторный дизайн, настоящая internal page не подключена |
| Подсказки URL | Штатный Gecko Urlbar — сохраняем, native QA впереди |
| Настройки новой вкладки | Палитры/анимации в дизайн-лаборатории; правый native panel впереди |
| Tab overview | Дизайн изучен; безопасный native overview впереди |
| Performance | Чистая tab eligibility policy; интеграция/показатели впереди |
| Закладки | Сохраняем Places; native UI не изменён |
| Downloads поверх сайта | Сохраняем Downloads и origin UI; сайты не редактируем |
| Дождь | Цветовая палитра, оригинальная дождливая сцена впереди |
| Appearance | 7 палитр и три motion-режима только в лаборатории |
| Private | Патч ограничен обычным окном; новая особая private тема и QA впереди |
| Галерея | 6 themed palettes + neutral; нет скачиваемых тем |
| Extensions | Native WebExtensions и signing остаются; расширения ещё не запускались |
| Сайт | Локальное responsive preview/FAQ, download CTA спрятан до реального релиза |

## Реальные критерии качества

Сопоставить с чистым закреплённым Firefox на одинаковом оборудовании: одинаковые настройки, профиль и разрешённые тестовые страницы, холодный/тёплый запуск; 1/10/30/60 вкладок, 5 повторов каждого состояния. RSS/working set и private bytes всей process tree, CPU/GPU, p95 input/frame time и idle/reclaim/resume, исключить повторное суммирование shared memory. Цель ~5% startup overhead или лучше, не утверждение. При 165 Гц кадр ≈6.06 ms, интерфейс обязан адаптировать эффекты, а не ценой responsiveness. 100 циклов open/close/newtab/decode/disable, измерить рост памяти и декодеры. Статическая нейтральная тема не держит фоновый декодер. Проверить uBlock Origin, Dark Reader, Bitwarden из официальных подписанных релизов на throwaway профиле без настоящих логинов, отдельные private permissions. Настройки пользователя и конфликт new-tab override остаются под его контролем.

Источники:
[Firefox Source Docs](https://firefox-source-docs.mozilla.org/) ·
[Mozilla Tab unloading](https://support.mozilla.org/en-US/kb/unload-inactive-tabs-save-system-memory-firefox) ·
[Add-on signing](https://support.mozilla.org/en-US/kb/add-on-signing-in-firefox) ·
[Extensions and private browsing](https://support.mozilla.org/en-US/kb/extensions-private-browsing) ·
[Application Update](https://firefox-source-docs.mozilla.org/toolkit/mozapps/update/docs/Concepts.html).


### Stage 3 · safe local assets

Две оригинальные static WebP сцены теперь заменили векторный placeholder в **local preview**, не являются native Gecko wallpaper UI. Отдельные palette/scene/motion controls, no network, Off убирает src, system high contrast suppresses art, reduced motion disables star movement. 
Нативная интеграция этой стадии ограничена точной упаковкой тех же двух local files через существующий `browser/app/moz.build` под исключительно dev identity. Изучены реальные `WallpaperCategories.jsx`, `WallpaperFeed.sys.mjs`, `Base.jsx` и их штатный upload flow: user file picker, MIME/limit checks, calculateTheme, Blob, profile file lock. Никаких новых privileged message routes, telemetry schema/prefs, about redirector, CSP or contentaccessible registrations не добавлено. Прямой автоматический newtab override потребовал бы доказанного per-window private state, existing wallpaper precedence, startup cache, CSP и built-in/XPI train-hop compatibility; до native QA это отложено. Stock newtab behavior/network remains upstream. См. STAGE3-WALLPAPERS.

### Stage 4 · About/support and update UI boundaries

The local preview has a quiet About section, fixed HTTPS project destinations (verified project Pages site, GitHub source release list/issue-new form with only a constant bug/idea title), no automatic navigation/HTTP/API calls or data submission. Dismissal state is session-local and independent from wallpaper state. The optional native SourceDev panel is inside upstream About dialog, exact app vendor/name/basename/channel + absence of updater/official-build guard. Native dismissal only writes one local UI preference after trusted user command. No native update logic, credentials, telemetry, updater signing/security, profile records or service endpoints changed. Source-dev has exactly one conservative unavailable update state; no "up-to-date" inference. A future independent production updater must retain native signed MAR verification and full product identity/security QA before distribution. See STAGE4-ABOUT-SUPPORT.
