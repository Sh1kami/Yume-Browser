# Реальная сборка — следующая рабочая среда

Текущий checkpoint на облачной машине с ограниченным диском не содержит полного Firefox. Windows-геометрия, Gecko CSS parsing, engine runtime и установка **не проверялись**. Не выполнять на занятом компьютере пользователя. Нужна выделенная Windows 11 x64 VM/runner: по [официальному руководству](https://firefox-source-docs.mozilla.org/setup/windows_build.html) минимум 40 GB свободно, RAM 8 GB рекомендуются; для чистой и форкнутой сборок/инструментов выделить существенно больше (предпочтительно 100–150 GB), ≥16GB RAM.

1. Сверить актуальный стабильный патч-релиз и [security advisories](https://www.mozilla.org/en-US/security/advisories/). Если закреплённая база устарела и есть security update, обновить pin, заново проверить точные source blobs и rebase до запуска. Официальный каталог релиза публикует SHA256SUMS и подпись; при использовании архива отдельно проверить доверенный Mozilla release key, detached signature и совпадение SHA256. Архив ещё не проверен. Не брать чужой готовый форк или бинарник из случайного источника.
2. Установить официальный MozillaBuild и зависимости по официальному Windows build guide, использовать MozillaBuild shell. Не отключать антивирус/системные защиты; не использовать реальный Firefox profile.
3. План для текущего exact Git pin (команды в MozillaBuild shell; это инструкция для следующей среды, ещё не запускалась на Windows):

```sh
git clone --depth 1 --single-branch --branch FIREFOX_162_0_2_RELEASE https://github.com/mozilla-firefox/firefox.git yume-upstream-162-0-2
cd yume-upstream-162-0-2
git rev-parse HEAD
git rev-parse HEAD^{tree}
```

Сверить ровно `240969af5975604545e2a230c17bcb3868808f45` / `3dbfa9cc645e6f7b76c5c32677b0ea838a96f5c0` и чистый working tree. В случае несовпадения остановиться. Если закреплённый релиз устарел, использовать отдельный проверенный обновлённый pin, а не обходить проверку.

```sh
./mach bootstrap
```

Выбрать обычный full desktop build (не artifact-only); ознакомиться с запрашиваемыми зависимостями. Базовый локальный `mozconfig`:

```sh
ac_add_options --enable-project=browser
mk_add_options MOZ_OBJDIR=@TOPSRCDIR@/obj-yume-baseline
```

```sh
./mach build
./mach run --help
```

Собрать чистый baseline. Проверить native startup в свежем изолированном тестовом профиле (отдельный каталог, не существующие профили; параметры запуска уточнить через штатный help). Эта неподписанная локальная разработческая сборка не для повседневного использования или распространения.

4. Только после baseline build применить маленький source patch из этого репозитория (заменить путь на действительный):

```sh
git apply --check /absolute/path/to/Yume-Browser/native/patches/0001-yume-native-chrome-palette.patch
git apply /absolute/path/to/Yume-Browser/native/patches/0001-yume-native-chrome-palette.patch
git diff --stat
```

В отдельном `mozconfig`/objdir собрать patched browser штатным mach. В одноразовом fresh profile opt-in `browser.yume.appearance.enabled=true` (в about:config); проверить также default false. Сравнить штатную и новую палитры. Нативные high contrast/forced colors, Windows system accent/Mica, light/dark, пользовательские темы, private/popup/minimized/fullscreen, фокус/keyboard, identity и permissions UI, scale 100/125/150%, 165 Hz. Никаких отключений sandbox, extension signing или upstream security. Тест общего layout на обычных веб-страницах.

5. Следующий patch — собственный branding по [Mozilla branding guide](https://firefox-source-docs.mozilla.org/browser/branding/docs/index.html), изоляция приложения/профиля/remoting/AUMID/registry/installer/update identity. Не переиспользовать официальный логотип/торговую марку как продукт, не открывать и не мигрировать пользовательские данные Firefox автоматически. Отдельный штатный импорт с согласием — после проверки. Проверить совместимость AMO и сформировать план подписанного собственного update channel и обновлений безопасности. Документация upstream: [configure options](https://firefox-source-docs.mozilla.org/setup/configuring_build_options.html).

6. Только частный ручной Windows CI на изолированном runner: pinned source/toolchain, PNG fixtures, synthetic profiles, reproducible architecture, hash artifact, native CSS lint/build, functional, sandbox/update/signing tests. Никакой автоматической публикации, чужих секретов или нестандартного отключения защит. Действительная Windows сборка, native E2E, подписанные обновления и installer требуют ресурсов и отдельной проверки; workflow пока не добавлен.
