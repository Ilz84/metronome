# spec — простота установки и первого запуска (done)

> Статус: **done (2026-12-14)** — проход 1 (device init, one-step install,
> авто-PROJECT.md; `tests/test_init.py` INIT-1..11) и проход 2 (глобальный
> инструмент `metronome`, `bootstrap.sh`, `selfupdate`; `tests/test_global.py`
> GLB-1..11) реализованы и приняты гейтом. Осталось: тег `v0.2.4` — по явной
> просьбе владельца.
> Хед возобновления: `.slim/deepwork/simple-install.md` → `.slim/deepwork/simple-install/progress.md`.
> Цель владельца: «сделать проект максимально простым в установке и использовании для человека».

## 1. Цель

Свести установку metronome в проект и первый запуск к **одной короткой команде**,
после которой у человека сразу рабочее состояние `doctor: READY` (включены команды
проекта и врата), и предложен коммит/пуш. На остальных устройствах остаётся только
`git pull && metronome init`.

**Основной путь — глобальная установка инструмента** (см. §10): один раз на машину
ставится команда `metronome`; далее в проекте `metronome install`, на устройстве
`metronome init`. Инструмент и артефакт проекта (`/.metronome/`) — разные уровни.

## 2. Проблемы сегодня (факты из кода, не догадки)

- `install.sh` — POSIX-sh из чек-аута kit; **target обязан быть корнем git-репо**
  (иначе `ERROR: target is not the git repository root`). Пользователь не знает путь
  к kit → путается с `../../..` (путь хрупкий и часто неверный).
- После установки `doctor` = `NOT_READY`: нужны `config/device` (id=, email=) и
  заполненный `PROJECT.md`. Человек не понимает, что это и зачем.
- `config/device` **не создаётся автоматически** (только шаблон `core/templates/device.sample`).
- Нет ни bootstrap-однострочника, ни команды `init` для устройства.
- Термины «волна», «карточка», «вердикт», «врата», «зона записи», «claim/аренда»
  нигде не объяснены простыми словами.

## 3. Ограничения и инварианты (не ломать)

- **Только POSIX `sh`**, без новых зависимостей (Python — опционально, только `full`).
- Layout 2 / ownership M-U-S: `update` перезаписывает только M-зону; U (`PROJECT.md`,
  `config/`) и S (`state/`) не трогает.
- `valid_id` (`kit/metronome:53`): `[A-Za-z0-9._-]`, начинается с alnum.
- Приоритет device: `config/device` авторитетна → fallback `git config metronome.devId`
  / `metronome.email` (`kit/metronome:98`).
- `doctor` блокирует при `PROJECT.md` == `core/templates/PROJECT.md` (побайтовое
  сравнение) и при пустом `id` в `config/device`.
- Хуки: `core.hooksPath` ставится **только если свободен**.
- Гейты репо: `tests/parity.py` (RU/EN-пары: код-блоки, inline-code, глубины
  заголовков, набор путей/URL), `DOC-1` (пути в README/AGENTS-BLOCK/docs/templates
  существуют после `profile=full`), `STA-8` (en-набор без кириллицы), `STA-10`
  (блок `AGENTS.md` ≤15 строк), install-lifecycle, CLI-цикл.
- Профиль по умолчанию — `standard`; реестр/атомарное взятие — только `full`.

## 4. Работы (W1–W4) и критерии приёмки

### W1. Один короткий путь установки

Два уровня (сделать оба; C — опционально):

- **A. Документарный однострочник (сейчас, дёшево).** Заменить в инструкции хрупкий
  путь на корень репо:
  ```sh
  git clone --depth 1 https://github.com/Ilz84/metronome.git /tmp/metronome \
    && sh /tmp/metronome/install.sh install "$(git rev-parse --show-toplevel)"
  ```
  Запускать из любого места проекта. Явно написать: **kit — это отдельный репозиторий**,
  его не «ставят внутрь» проекта; установщик берёт target = корень твоего репо.
- **B. `bootstrap.sh` в корне kit-репо (целевое).** Одна команда без знания путей:
  ```sh
  curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/main/bootstrap.sh | sh
  ```
  bootstrap: (1) проверить, что мы в git-репо, взять `TARGET=git rev-parse --show-toplevel`;
  (2) склонировать kit во временный каталог (`mktemp -d`); (3) выполнить
  `install.sh install "$TARGET"`; (4) пройти device-init (W2), fill PROJECT.md (W3),
  `doctor` (W3), напечатать коммит/пуш (W4); (5) удалить temp. Поддержать флаги
  `profile=`, `lang=`, `--dry-run`, `--no-init`, `--id`, `--email`.
- **C. Глобальная команда (опционально).** `bootstrap.sh --install-command <dir>`
  кладёт в `<dir>` тонкий диспетчер `metronome-install` (или `metronome`), чтобы
  работало `metronome install`. Писать **вне проекта** — только по явному согласию;
  по умолчанию не делаем.

**Приёмка W1:** из чистого репо одна из команд доводит до `READY` без ручного поиска
путей; `--dry-run` печатает план; не-git каталог даёт понятную ошибку с `next:`.

### W2. Авто-генерация device id + email

Реализовать в **одной** функции (переиспользовать из CLI, чтобы не дублировать):

- **id:** забавная произносимая «абракадабра» `<прилагательное>-<существительное>-<NN>`
  (напр. `brisk-otter-42`, `calm-panda-07`), из встроенных небольших списков;
  обязана проходить `valid_id`; при `full` — проверять уникальность по
  `config/dev-ids.txt`, при коллизии перегенерировать.
- **email:** порядок — (1) уже существующий `config/device`; (2) `git config --get
  user.email` (проект); (3) `git config --global --get user.email`; (4) интерактивный
  запрос на TTY; (5) иначе пусто + предупреждение (email не блокирует doctor).
- Записать `config/device` (`id=`, `email=`); при `full` — добавить id в
  `config/dev-ids.txt`. **Идемпотентно:** существующий id не перетирается без `--force`.

**Приёмка W2:** чистый install без аргументов даёт валидный непустой id; email берётся
из git (local→global) или спрашивается; повторный запуск id не меняет.

### W3. Авто-заполнение PROJECT.md, doctor и глоссарий

- Детект стека для раздела 2 (команды) и раздела 4 (врата): `package.json` (scripts
  test/lint/build), `pyproject.toml`/pytest, `Makefile`, `go.mod`, `Cargo.toml`,
  `composer.json` и т.п. Раздел 1 (имя = имя каталога), раздел 3 (основная ветка из
  `origin/HEAD`, protected = `main`(+`claims` в `full`)). Авто-значения пометить
  (напр. `(авто — проверь)`), но файл обязан отличаться от шаблона, чтобы `doctor` прошёл.
- В конце install прогнать `metronome doctor` и напечатать `result:` и `next:`.
- **Глоссарий простыми словами:** волна, задача/карточка, роль, зона записи, вердикт,
  врата (DoD), claim/аренда — куда-то пользовательское (README сворачиваемым блоком;
  при желании — отдельный `docs/<lang>/GLOSSARY.md`). При новом документе — обязательная
  RU/EN-пара (parity).

**Приёмка W3:** сразу после install `doctor` = `READY`; PROJECT.md содержит реальные
команды/врата; глоссарий доступен человеку; en-версия без кириллицы (STA-8).

### W4. Предложение commit+push и команда `metronome init`

- После READY install печатает точные команды (по политике установки):
  ```sh
  git add .metronome AGENTS.md
  git commit -m "chore: install metronome"
  git push origin main
  ```
  (`config/device` и `state/` уже в `.metronome/.gitignore` — не коммитятся.)
- **Новая команда `metronome init`** — device-level (для этого устройства): создать
  `config/device` (id+email, W2), зарегистрировать dev-id (`full`), при желании
  `--project` — (пере)заполнить PROJECT.md, затем `doctor`. Идемпотентна.
- Итоговая строка: «на других устройствах достаточно `git pull && .metronome/metronome init`».

**Приёмка W4:** install предлагает коммит; на втором клоне `metronome init` доводит до
`READY` и не перетирает общее.

## 5. Предварительный UX (целевые сценарии)

**Первый человек / первая машина (после реализации):**
```
$ cd /path/to/your/project
$ curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/main/bootstrap.sh | sh
... установка ядра ...
... device id: brisk-otter-42 (email: me@example.com) ...
... PROJECT.md заполнен: тесты = pytest; врата = pytest rc0 ...
result: READY
next:
  git add .metronome AGENTS.md
  git commit -m "chore: install metronome"
  git push origin main

С других устройств: git pull && .metronome/metronome init
```

**Вторая машина:**
```
$ git pull
$ .metronome/metronome init        # свой id/email, doctor → READY
```

**Ежедневно:** агент стартует с `.metronome/metronome start`; человек — судья приёмки.

## 6. Тесты и гейты (что обновить/добавить)

- `tests/test_install_lifecycle.py`: ожидать созданный `config/device` и `doctor READY`.
- Новый `tests/test_init.py`: генерация id проходит `valid_id`; уникальность; порядок
  email (local→global→prompt→empty); идемпотентность `metronome init`.
- Новый кейс: авто-заполнение PROJECT.md → `doctor READY`; метки авто-значений.
- DOC-1: новые пути в README/docs/templates существуют после `full`.
- parity: при новом `GLOSSARY.md` — RU/EN-пара с идентичными код-блоками/заголовками.
- STA-8: en-версии без кириллицы. STA-10: блок ≤15 строк (не растим).
- `bootstrap.sh`: `sh -n`/`dash -n` rc0; shellcheck opt-in; smoke-прогон в temp-репо.
- Полный прогон: `pytest` 0 failed (сейчас 109 passed, 2 skipped — держать планку).

## 7. Решения (приняты владельцем-исполнителем; курс — минимум участия человека)

1. **Глобальная установка — да** (§10). Инструмент `metronome` ставится один раз на
   машину, user-level, без sudo; проект получает артефакт `/.metronome/` как и раньше.
2. **Профиль по умолчанию — `standard`, единообразно для всех устройств.** `full`
   подключается осознанно (`metronome install profile=full`). *Почему не авто-выбор:*
   профиль записан в коммитируемом `manifest.txt`; если машина с Python поставит `full`,
   а другая без Python — на второй реестр не заведётся. Единый дефолт = одинаковая
   надёжность на всех устройствах. Install печатает подсказку про `full`, если Python найден.
3. **PROJECT.md автозаполняется всегда** (install/init), флаг `--no-fill` — escape.
4. **Коммит установки — прямо в `main`** (установка вне методологии карточек). **Пуш —
   только по явному согласию**: флаг `--push` или интерактивный `y/N`; молча не пушим
   (публичное необратимое действие). Флаг `--commit` — авто-коммит без пушa.
5. **`curl | sh` закрепляем по тегу** (`.../vX.Y.Z/install.sh`); `@main` — явный opt-in.
   Воспроизводимость и контроль supply-chain важнее «всегда свежее».
6. Язык «абракадабры» id — en-слова (переносимо, ASCII в коммитах). Списки небольшие,
   уникальность обеспечивается суффиксом и проверкой реестра.

Открытых блокирующих вопросов нет; детали реализации — за проходом deepwork + oracle-ревью
плана (надёжность глобального пути).

## 8. Файлы, которые вероятно затрагиваются

- `install.sh` — device-init, fill PROJECT.md, `doctor`, подсказка коммита, флаги.
- `kit/metronome` — новая команда `init`; help; переиспользование генератора id.
- `kit/templates/{en,ru}/PROJECT.md` — подсказки/метки авто-значений (пара).
- `kit/docs/{en,ru}/SETUP.md` — новый поток установки (пара).
- `README.md`, `README.en.md` — однострочник установки, глоссарий.
- Новое: `bootstrap.sh` (корень kit-репо); опц. `kit/docs/{en,ru}/GLOSSARY.md` (пара).
- Тесты: `test_install_lifecycle.py`, новый `test_init.py`, `test_docs_integrity.py`, `test_static.py`.
- `CHANGELOG.md`, `works/HANDOFF.md`, `VERSION` (релиз).

## 9. Риски

- Вызов CLI из `install.sh`: аккуратно с `METRONOME_PYTHON`, не-git, TTY-детект.
- Идемпотентность: `update` не должен затирать `config/device`; `init` — безопасен повторно.
- DOC-1/parity при новых доках и путях — держать в одном месте и в паре RU/EN.
- Платформа: только Git Bash на Windows (нет PowerShell/cmd); явно писать в доке.

## 10. Глобальная установка инструмента (design)

### 10.1 Два уровня — не путать

- **Инструмент (машина):** глобальная команда `metronome` + кэш kit. Ставится **один
  раз на устройство**, user-level.
- **Артефакт проекта (репозиторий):** каталог `.metronome/` + блок в `AGENTS.md`.
  Коммитится, одинаков на всех устройствах (как сейчас).

Меняется **только точка входа**; методология, профили, M/U/S-ownership и гейты — те же.
Значит, надёжность *фреймворка* не меняется; добавляется надёжность *инструмента доставки*.

### 10.2 Что ставится и куда

- `~/.local/bin/metronome` — тонкий POSIX-sh **диспетчер** (при желании избежать
  коллизии имён с внутрипроектной `.metronome/metronome` — имя `metronome-install`).
- `~/.local/share/metronome/kit/<version>/` — **кэш kit** (`install.sh` + `kit/`).
- Ни sudo, ни системных каталогов; на Windows — внутри Git Bash, всё под `$HOME`.
- Если `~/.local/bin` не в `PATH`, установщик печатает ровно одну строку для профиля шелла.

### 10.3 Одна команда, режим по контексту

Диспетчер смотрит на `cwd`:
- **вне установленного проекта** — доступны `install`, `selfupdate`, `version`;
- **внутри `.metronome/`** — рабочие команды как сегодня (`start`, `doctor`, `board`,
  task/verdict/merge, `init`, `update`, `lang`).

Это тот же код, что лежит в кэше, — расхождения «глобальное vs проектное» нет.

### 10.4 Дельта команд

- `metronome install [target] [profile=] [lang=] [--commit] [--push] [--no-fill] [--dry-run]`
  — kit в проект + device-init (W2) + заполнение PROJECT.md (W3) + `doctor`.
- `metronome init [--id <id>] [--email <email>] [--project]` — устройство: `config/device`
  + запись dev-id + `doctor`; идемпотентно.
- `metronome selfupdate [<version>|--from <tag>]` — обновить кэш (по умолчанию —
  последний тег; числовое сравнение версий; `--check` только печатает выбор).
- `metronome version` — версия инструмента и версия проекта (и дрейф).
- Существующие `upgrade`/`update` берут kit **из кэша**, а не из произвольного чек-аута.
- Сетевой вход — `bootstrap.sh` (пин по тегу); `install.sh --global` строит кэш
  из чек-аута и годится для офлайна/`selfupdate --from`.
### 10.5 Целевые сценарии (минимум участия человека)

**Один раз на машину:**
```
$ curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/v0.2.4/bootstrap.sh | sh -s -- --global
metronome: global install
  kit       v0.2.4 -> ~/.local/share/metronome/kit/0.2.4
  command   ~/.local/bin/metronome   (~/.local/bin уже в PATH)
done. В проекте: metronome install
```

> Сетевой вход один — `bootstrap.sh` по тегу: он клонирует **тот же** тег и
> вызывает `install.sh --global` из чек-аута (`DEFAULT_REF` в скрипте совпадает
> с `VERSION`). Голый `curl .../install.sh | sh` не может собрать кэш (у пайпа
> нет соседнего `kit/`) и честно отказывает с подсказкой на `bootstrap.sh`.

**В проекте (первый человек):**
```
$ cd my-project
$ metronome install
  project: my-project @ main
  profile: standard            (Python нет; для реестра: metronome install profile=full)
  device:  brisk-otter-42      (email: me@example.com — из git config)
  PROJECT.md: заполнен         (тесты: pytest; врата: pytest rc0)
result: READY
Закоммитить и запушить? [y/N] y
  git add .metronome AGENTS.md && git commit -m "chore: install metronome" && git push
done. Другие устройства: git pull && metronome init
```

**Второе устройство:**
```
$ cd my-project && git pull
$ metronome init
  device: calm-panda-07 (email: me@example.com)
result: READY
```

> `git pull` = `fetch` + слияние в один шаг, поэтому отдельный `git fetch` не нужен.
> Хочешь сначала осмотреться — `git fetch origin && git merge --ff-only origin/main`.
> Важно: артефакт (`/.metronome/`, `AGENTS.md`) должен быть **уже запушен** первым
> устройством, иначе `init` его локально не найдёт.

**Обновление инструмента и проекта:**
```
$ metronome selfupdate          # кэш инструмента -> последний тег
$ metronome version
  tool:    0.2.4
  project: 0.2.3  (в проекте выполни: metronome update)
$ metronome update              # перезапись M-зоны проекта из кэша
```

### 10.6 Что автоматизировано

| Шаг | Ручной ввод | Авто |
|---|---|---|
| Установка инструмента | один `curl\|sh` (по тегу) | кэш, диспетчер, PATH-подсказка |
| kit в проект | — | clone из кэша, layout-2 |
| device id | — | генерация (W2) |
| email | только если нет в git | git local → global → prompt |
| PROJECT.md | — | детект команд/врат (W3) |
| Проверка | — | `doctor` → READY |
| Коммит/пуш | «y/N» или `--push` | авто-коммит по `--commit` |

### 10.7 Надёжность (ответ на вопрос владельца)

- **Единственная логика** — `install.sh` в кэше; диспетчер тонкий → одинаковое поведение online/offline.
- **Версионирование:** кэш держит конкретную версию; проект пишет `version=` в `manifest.txt`;
  `metronome version` показывает оба; обновления (`selfupdate`/`update`) — осознанные.
- **Офлайн:** кэш позволяет ставить/обновлять проекты без сети.
- **Единый профиль** на всех устройствах (решение §7.2) убирает «работает, только где есть Python».
- **Безопасность отказа:** диспетчер пишет только в свой кэш; `install`/`init` идемпотентны;
  `update` не трогает U/S.
- **Доверие:** один раз, user-level, по тегу, без телеметрии и sudo; bootstrap
  сверяет `VERSION` клона с запрошенным тегом.
- **Windows:** только Git Bash; никакого админа/реестра.

### 10.8 Риски и смягчения

| Риск | Смягчение |
|---|---|
| Коллизия имён global vs `.metronome/metronome` | одна команда с режимом по cwd, либо имя `metronome-install` |
| Разные версии инструмента на устройствах | `version` показывает дрейф; `update` сводит проект к одной версии |
| Supply chain при `curl \| sh` | пин по тегу + сверка `VERSION`; `@main` — явный opt-in |
| Расхождение профилей устройств | единый дефолт `standard` (§7.2) |
| Ненужный авто-пуш | пуш только по `--push`/`y`; по умолчанию печатаем команды |

### 10.9 Влияние на гейты

- install-lifecycle тесты расширить: `install --global` в temp-`$HOME` + работа диспетчера.
- Пользовательские доки про глобальный путь — RU/EN-пара (parity), без кириллицы в en (STA-8).
- Перед реализацией — **одно короткое oracle-ревью** плана (надёжность/безопасность global-пути).

### 10.10 Поведение при отказе (`n`) и в non-TTY

- Ответ `n` (или отсутствие TTY): **ничего не коммитим и не пушим**. Устройство уже
  рабочее (`READY`), но артефакт остаётся только в рабочем дереве этого устройства.
- Инструмент печатает готовые команды для отложенного коммита и `next:` на них:
  ```
  git add .metronome AGENTS.md
  git commit -m "chore: install metronome"
  git push origin main
  ```
- Подсказка «другие устройства: `git pull && metronome init`» печатается **только после
  успешного пуша**; иначе вместо неё — «сначала закоммить и запушь, иначе другие
  устройства не увидят `.metronome/`».
- Флаги: `--commit` — авто-коммит без пушa; `--push` — коммит+пуш без вопроса.
- Дефолт в non-TTY (CI) — `N` (безопасно, без молчаливого коммита).
- Повторный запуск идемпотентен: уже заведённый `config/device` не перетирается.
