# Yume Browser — независимая разработка

**Статус: исходники + дизайн-превью, не готовый браузер.** Цель — отдельный Windows-браузер на настоящем Gecko, исходя из Firefox, а не WebView/Electron. Первая зафиксированная база Firefox **162.0.2**; точная ревизия и источники в `upstream-lock.json`.

Yume — независимый проект на основе открытого кода Firefox и Gecko. Он не связан с Mozilla и не одобрен ею.

Yume is an independent project based on Firefox and Gecko open-source code. It is not affiliated with or endorsed by Mozilla.

Что уже есть:
- Маленький настоящий патч Windows chrome к закреплённым upstream-файлам. Палитра выключена по умолчанию; защищённые, приватные, высококонтрастные и пользовательские темы не подменяются. Патч применён и проверен на точных оригинальных Git blobs. Gecko не скомпилирован.
- Независимые модули строгой проверки описаний тем и консервативных решений о декодере/сне вкладок. Только чистые функции, не подключены к Gecko. Шесть автоматических тестов.
- Адаптивная локальная дизайн-лаборатория: семь цветовых вариантов, нейтральный режим, мягкая и желейная анимация/выключение, доступные кнопки, FAQ. Браузерная схема исключительно демонстрационная, не фальшивая навигация. Теперь две оригинальные готовые статичные аниме-сцены — закат и дождь; видеосцены ещё не производились.
- Историческое Stage 1 превью проверено в Chromium на пяти ширинах. Stage 3 проверяет новый HTTP-вход/ресурсы и controller, но новый визуальный runtime не запускался.

## Проверить локально, не устанавливая браузер

При наличии Node.js 24+ и Python 3, из корня этого репозитория:

```sh
node --test tests/core.test.mjs
python -m http.server 8765 --bind 127.0.0.1
```

Открыть **http://127.0.0.1:8765/preview/** в существующем браузере. Это не запуск Yume. Остановить сервер Ctrl+C.

## Следующие этапы

1. Реальный upstream build в отдельной Windows-среде; безопасная изоляция профиля, контроль актуальности upstream.
2. Первая нативная сборка с палитрой; локальная новая вкладка, настройки и корректная остановка/выгрузка декодера.
3. Собственные законно лицензированные сцены, каталог тем, тонкая анимация, проверка контраста/доступности.
4. Native TabUnloader, измерения 1/10/30/60 вкладок, проверка расширений, sandbox, безопасного обновления и профилей.
5. Собственные branding/installer/update identity; подписанный тестовый релиз после всех проверок. Сайт с кнопкой скачивания только после действительного релиза.

Никакая экономия памяти, FPS, поддержка конкретных расширений, собственный профиль/установщик или готовность к повседневному использованию пока не подтверждены.

[Архитектура](docs/ARCHITECTURE.md) · [Windows build](docs/BUILD-WINDOWS.md) · [QA](docs/QA.md) · [Ресурсы и лицензии](ASSETS.md)

## Stage 2 · изолированный source-dev overlay

Второй нативный патч вводит экспериментальные отдельные имена, профиль и идентичность разработки Yume. Сборка отказывается от официального branding/канала и общих Mozilla updater/helpers; для изолированной лаборатории updater не компилируется. Поэтому этот вариант **только для разработки в одноразовой VM**, не установка, релиз или повседневный браузер. Sandbox, подписи расширений и проверка MAR остаются обязательными, telemetry-предпочтения не изменены.

`tools/prepare_overlay.py` проверяет offline exact upstream HEAD/tree/version, чистый самостоятельный checkout, Git blobs, хеши, восемь допустимых путей, отсутствие скрывающих изменения index flags, затем по явной команде применяет оба патча и проверяет все выходные хеши. Полный Gecko по-прежнему не скачан.

```sh
python -m unittest discover -s tests -p 'test_*.py'
node --test tests/core.test.mjs
```

12/12 синтетических Python и 6/6 Node тестов проходят. Оба патча совместно проверены на семи точных upstream файлах (маленький синтетический Git checkout, восемь итоговых файлов); production CLI отвергает этот синтетический tree. Ни configure через mach, ни native EXE, ни extension/runtime/производительность не проверены. [Точная инструкция Windows и ограничения](docs/BUILD-WINDOWS.md) · [Stage 2: identity и release gates](docs/STAGE2-IDENTITY.md).

## Сайт проекта / Project site

**[Сайт Yume](https://sh1kami.github.io/Yume-Browser/)** · [Исходники сайта в gh-pages](https://github.com/Sh1kami/Yume-Browser/tree/gh-pages). GitHub Pages опубликован и проверен. Сайт описывает проект и дизайн-превью, не готовый нативный браузер.

[Source-only dev-preview v0.1.0-dev-preview.1](https://github.com/Sh1kami/Yume-Browser/releases/tag/v0.1.0-dev-preview.1) · [ZIP исходников (не установщик)](https://github.com/Sh1kami/Yume-Browser/archive/refs/tags/v0.1.0-dev-preview.1.zip).


## Stage 3 · оригинальные локальные обои

Две оригинальные иллюстрации Yume (1672×941, суммарно 426,698 bytes WebP) уже встроены в локальную дизайн-лабораторию. Отдельно выбираются семь цветов, «Закат / Дождь / Выкл» и движение. Off не сбрасывается при смене палитры; high contrast и reduced motion уважаются. Никаких новых видео, загрузок с внешних сервисов или фоновых анимаций.

Третий точный нативный патч добавляет **только локальные файлы ресурсов** в отдельный Windows source-dev build Yume: `dist/bin/yume/wallpapers/yume-sunset.webp` и `yume-rain.webp`. После реальной сборки пользователь выбирает один файл штатным импортом обоев Firefox, если picker доступен. Не меняем newtab redirector, CSP, акторы, настройки/данные Firefox, RemoteSettings, telemetry или updater. Нет автоимпорта и заявления о готовой нативной новой вкладке.

**Stage 2 остаётся неизменным.** Для полного Stage 3 в отдельном чистом pinned checkout вместо обычного Stage 2 apply:

```sh
python tools/prepare_wallpapers.py check --checkout /absolute/path/to/yume-upstream-dev
python tools/prepare_wallpapers.py apply --checkout /absolute/path/to/yume-upstream-dev --confirm-source-dev-only
```

Три text patches + две бинарные добавки проверяются и применяются вместе. 18/18 Python, 10/10 Node (реальный локальный HTTP entrypoint и DOM-double controller); все 11 результирующих файлов проверены на independent exact-source-fragment fixture из восьми официальных blobs. Production CLI отклоняет синтетический tree. Ни новый Chromium/Gecko render, ни mach configure/build, ни настоящий native picker не выполнены на этой стадии. [Stage 3: точный контракт, ограничения и QA](docs/STAGE3-WALLPAPERS.md).

## Stage 4 · «О Yume», поддержка и обновления

В локальном превью есть раздел «О Yume»: состояние разработки, ссылки на сайт Yume и исходные выпуски, две явные кнопки для формы GitHub Issues (ошибка/идея), мягкое напоминание о звёздочке только внутри About и локальное закрытие. Только сам пользователь в своём аккаунте GitHub открывает форму, проверяет текст и нажимает Submit; содержимое компьютера, логины и логи не прикладываются. Ссылки не открываются автоматически. Сайт Yume опубликован на GitHub Pages; Windows-установщика нет.

Четвёртый нативный source patch добавляет аналогичный компактный раздел в настоящий upstream About dialog, **только** для exact Yume source-dev identity без updater. Штатные Mozilla updater, security/signing, license/credits, telemetry и пользовательские данные не меняются. Статус обновлений: «Проверка недоступна в source-dev», не «последняя версия». Открытие списка исходных выпусков — не проверка подписи и не установка. Реальный подписанный собственный native updater нужен перед дистрибуцией.

Для всех четырёх патчей используется новый альтернативный helper на чистом pinned checkout:

```sh
python tools/prepare_about.py check --checkout /absolute/path/to/yume-upstream-dev
python tools/prepare_about.py apply --checkout /absolute/path/to/yume-upstream-dev --confirm-source-dev-only
```

Stage 2 и 3 source overlay/asset contracts неизменны. 22/22 Python, 15/15 Node; 11 точных официальных исходных blobs в маленьком независимом synthetic Git checkout, 14 итоговых files/hash/index PASS. Реальный native About, configure/build/installer/update check и внешние GitHub действия не выполнялись. Локальное дизайн-превью предшествующего точного checkpoint 96af3b9 было визуально проверено в Chromium 158 с браузерным sandbox: 1440px desktop, два варианта сцены, About и 430px mobile, без внешних запросов или ошибок. Это не Gecko runtime. [Stage 4: подробный контракт и все ограничения](docs/STAGE4-ABOUT-SUPPORT.md).

Исходный код Yume и сайта лицензируется по [MPL-2.0](LICENSE). Оригинальные статичные иллюстрации указаны отдельно в [ASSETS.md](ASSETS.md); лицензия на код сама по себе не является новой лицензией на эти изображения.
