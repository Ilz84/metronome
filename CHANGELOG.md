# Changelog

Формат — [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/).
Версия установки фиксируется в `.metronome/manifest.txt`; тег `v<version>`
указывает на коммит релиза.

## Unreleased

### Добавлено

- **Статичный HTML-дашборд.** `kit/tools/dashboard.py` (устанавливается в
  `.metronome/core/tools/` при profile=full, рядом с `claim.py`) рендерит снимок
  `metronome board --json` в самодостаточный HTML: инлайн-CSS, без JS/сети/портов;
  вход — автовызов CLI, `--json-file`, stdin или явный `--metronome PATH` (без
  чтения stdin); все JSON-строки экранируются (`html.escape`). Вывод: stdout при
  rc 0 — чистый HTML (то же документированное исключение, что у `board --json`),
  режим `--out` печатает `WROTE <path>` и `next:`. Доказательство —
  `tests/test_dashboard.py` (DASH-1..5).

- **Страж бюджета router-блока.** `tests/test_static.py::test_sta10_agent_block_budget`
  (STA-10): `AGENTS-BLOCK.md` и `AGENTS-BLOCK.ru.md` — не больше 15 строк. Критерий
  «≤15» уже однажды незаметно дрейфовал до 20 (`works/rab_reconcile.md`); теперь
  рост блока красит тест. Попутно: CI-джоб `lint` компилирует все `kit/tools/*.py`
  (был только `claim.py`).

- **Контракт A2A (design-only).** `works/spec_a2a.md` фиксирует, как Agent2Agent
  v1.0 транспортирует иерархическую разработку, debate и удалённых специалистов,
  не заменяя git, карточки, claim, вердикты и merge. Роли/Agent Card, маппинг
  `metadata.metronome`, lifecycle и 7 врат доверия (TLS, allowlist + pinning
  SHA-256 карточки, authN/authZ, недоверенный контент, merge-гейт, аудит).
  Удалённый verdict — advisory; канонический пишет локальный доверенный актор.
  Код, SDK и зависимости не добавлены — реализация остаётся backlog.

- **Параллельный e2e-прогон.** `pytest-xdist` в dev-группе, `pytest` по умолчанию
  запускается с `-n auto` (не больше 4 воркеров: тяжёлые git/sh-тесты не должны
  голодать друг друга); последовательный режим — `pytest -n0` для отладки.
  Полный прогон на 8 ядрах: ~335 с → ~86–88 с, состав тестов не менялся.

- **`metronome board --json`.** Read-only снимок работы: `version`/`profile`/`lang`,
  волны с задачами (`approved`, `rejected`, `pending`, `claimed`, `open`,
  owner/branch claim'а), сводные счётчики, кэш claim'ов (`full`) и `next`. Это
  единственное исключение из правила «последняя строка — `next:`»: машиночитаемый
  вывод содержит действие в поле `next`, а не отдельной строкой. Доказательство —
  `BRD-6`, `BRD-7`.

- **Статичный HTML-дашборд и его сервер.** `kit/tools/dashboard.py` рендерит
  снимок `board --json` в self-contained HTML (full-профиль устанавливает его в
  `core/tools/`): вход `--json-file`, piped stdin (пустой — фолбэк в CLI), автовызов
  CLI или явный `--metronome PATH` (без чтения stdin). Режим `--serve` поднимает
  stdlib-сервер только на 127.0.0.1 (loopback, `--port`, 0 — эфемерный), каждый
  запрос перерендеривает свежий снимок; остальные пути — 404, ошибка источника —
  500 с причиной без трейсбека; stdout при старте `SERVING <url>` + `next:`;
  `--serve` несовместим с `--out`. В stdout без `--out` при rc 0 — чистый HTML
  (то же документированное исключение). Доказательство — `DASH-1..6b` в
  `tests/test_dashboard.py`.

- **Человеческий агрегат решений.** `metronome board` и `metronome start` при
  наличии вердиктов печатают строку `verdicts: A approved, R rejected, P pending`
  рядом со сводкой. `board --json` не менялся. Доказательство — `BRD-2/3/4/5`.

### Исправлено

- **Ложный `ALREADY_MERGED`.** Повторный merge определяется по точному префиксу
  subject `merge(<tid>):`, а не по подстроке: посторонний коммит
  `re-merge(t1): ...` больше не выдаётся за уже влитую задачу. Доказательство —
  `tests/test_cli_cycle.py::test_cli11_merge_ignores_similar_subject`.
- **Один разбор строки решения.** `verdict_decision_lines`/`verdict_decision_line`
  — общий helper для `board` и `merge`; регекс `**APPROVE**|**REJECT**` больше не
  дублируется. Разбор якорный по ведущему токену: `**REJECT**` остаётся
  rejected, даже если в пояснении есть `APPROVE`; незаполненный шаблон — pending
  (`BRD-5`, `CLI-5`, `CLI-10`).
- **Контракт `board --json` при отказе.** Чистый JSON гарантирован только при
  rc 0; при ошибке потребитель сначала проверяет rc, а диагностика идёт
  человеческим путём. Зафиксировано в `works/spec_cli.md` (§3.4/§5.2).
- **CI.** Джоб `test` теперь тянет теги (`actions/checkout` с `fetch-depth: 0`):
  без них `REL-2` падал на обоих раннерах («expected at least one release tag»).
- **Мёртвые релизные врата.** `on.push` теперь включает `tags: ['v*']`: push тега
  запускает workflow, и джоб `release-check` (tag ↔ VERSION ↔ CHANGELOG) реально
  выполняется, а не остаётся недостижимым. `tests/test_static.py::test_sta9_release_check_trigger`
  фиксирует триггер.
- **Повторный `merge`.** `ALREADY_MERGED` определяется до требования ветки: после
  успешного merge HEAD стоит на базе вне `agent/*`, и повторная команда без
  `--branch` снова отвечает `ALREADY_MERGED`, а не `cannot resolve the task branch`.
- **Пустой вердикт.** Шаблонный плейсхолдер `**APPROVE** | **REJECT**` не считается
  решением: `merge` останавливается с «verdict decision is not filled», а не с
  ложным «decision is REJECT».
- **`board` различает решения.** Заполненный вердикт показывается как
  `[approved]` / `[rejected]` (раньше любой вердикт был `[reviewed]`); `next:`
  ведёт к merge только при наличии approved, к разбору замечаний — при rejected,
  к заполнению решения — при pending. `tests/test_board.py::test_board_marks_verdict_decisions`.

### Изменено

- **Router-блок сокращён до 15 строк** (`AGENTS-BLOCK.md`, `AGENTS-BLOCK.ru.md`):
  первый хоп сжат до «start → следуй `next:`, при `NOT_READY` — doctor»; правила
  Hard rules/специфика и Never объединены в компактные пункты. Профильная секция
  `metronome:profile-process` и все пути сохранены (`PROF-1/2`, `DOC-1`, parity en/ru).
  Установщик (install.sh) не менялся; закрывает цель rab §13/Ф1.2 (T3.2).

## 0.2.2 — 2026-12-11

Релиз координации устройств: обещание «M агентов» доказано на уровне CLI.

### Добавлено

- **CLI-тесты многогентной координации («M агентов»).** `tests/test_cli_cycle.py`
  покрывает на уровне CLI то, что раньше проверялось только слоем `claim.py`:
  два устройства на одном remote — конкурентный `task take` (один `CLAIMED`,
  второй `HELD_BY_OTHER` с rc 2), takeover просроченного lease (`TAKEN_OVER` с
  подсказкой resume) и сериализация двух merge (второе устройство интегрирует
  результат первого); плюс видимость чужих claim'ов в `task list`/`board`.

- **`COORDINATION.md`** (en/ru): пошаговый проход по двум устройствам — взятие
  карточки, `HELD_BY_OTHER` у второго, takeover по истечении аренды.

### Managed block

Маркеры `metronome:begin` / `metronome:end` без изменений; diff управляемого
блока относительно 0.2.1 пуст.

## 0.2.1 — 2026-12-11

Релиз честности ввода и вывода: экранирование подстановок, честный `status`,
profile-aware подсказки.

### Исправлено

- **Подстановки в карточках и вердиктах.** Значения `--zone`, `--role`, имя ветки
  и dev-id экранируются перед подстановкой в шаблон (`sed_esc`): символы `&`, `|`,
  `\` больше не портят карточку/вердикт молча и не ломают строку `next:` (раньше
  `|` в зоне давал `sed: unknown option to s`, а `&` тихо искажал вывод).
- **`status` — честная версия.** `metronome status` берёт версию/профиль/язык/
  раскладку из манифеста (источник истины), а не из устаревшего снимка
  `state.json`; при расхождении печатает пометку про кэш и `doctor`.
- **Шапки хуков.** Комментарии `pre-push` и `prepare-commit-msg` указывают реальный
  путь `.metronome/core/hooks/...` (было `.metronome/hooks/...`).
- **Подсказки профиля.** `start` и `board` в `standard`/`lite` больше не советуют
  `task take` (недоступен без `full`), а ведут к карточке и её зоне записи.

### Managed block

Маркеры `metronome:begin` / `metronome:end` без изменений; diff управляемого
блока относительно 0.2.0 пуст.

## 0.2.0 — 2026-12-11

Релиз координации: обзор волны одной командой и ускоренный тест-контур.

### Добавлено

- **`metronome board`.** Read-only обзор волны без сети: по каждой задаче
  `[open]` / `[reviewed]` / `[claimed]`, итог «волн / задач / вердиктов / открытых»,
  для `full` — строка кэша claim'ов, и `next:`. Один вызов заменяет ручной обход
  карточек, вердиктов и реестра — дешевле по контексту для оркестратора.
  `start` печатает компактную строку `board:` при наличии карточек.

### Изменено

- **Скорость тест-контура.** Свежая установка кэшируется на уровне сессии
  (`tests/conftest.py`): тесты, которым нужна лишь валидная свежая установка,
  копируют готовое дерево вместо повторного `install.sh`. Update, legacy-миграция,
  отказ по маркерам и чужой `core.hooksPath` по-прежнему идут через настоящий
  установщик. Полный прогон ускорен примерно на 12–17 % без ослабления проверок.

### Managed block

Маркеры `metronome:begin` / `metronome:end` без изменений; diff управляемого
блока относительно 0.1.2 пуст.

### Известные ограничения 0.2.0

- `board` — read-only: запись состояния и реестр остаются за `task`/`verdict`/`merge`.
- Единый дашборд проекта (общий обзор волн и прогресса) — в бэклоге идей, не в этом релизе.
- Полный pytest всё ещё ~6–7 мин (тяжёлые e2e доминируют); дальнейшее ускорение — по мере надобности.

## 0.1.2 — 2026-12-11

Релиз дисциплины установщика: одна каноническая семантика маркеров, безопасное
снятие, детект `python` и честный `status`.

### Исправлено

- **Маркеры `AGENTS.md` — одна семантика.** Проверка, запись и удаление блока
  используют одно правило (`block_report`): строка тримится, `begin` должен
  начинаться с колонки 1, `end` — совпадать точно. Отступ или хвост прозы на
  строке маркера, `begin`+`end` в одной строке и дрейф теперь отклоняются с бэкапом;
  хвостовые пробелы после `end` нормализуются при записи (раньше проверка
  проходила, а запись молча не обновляла блок). При снятии полу-блок оставляется
  на месте с предупреждением, а `uninstall` доводится до конца с отчётом остатков.
- **`verdict new` — реальная ветка.** Подстановка ветки в шаблон вердикта идёт
  до замены `<task-id>` (раньше паттерн ломался и оставался плейсхолдер);
  добавлен флаг `--branch`, а без ветки на текущем HEAD она берётся из ветки,
  содержащей `--sha` — без фантомных имён.
- **Реестр без глобального `python3`.** CLI ищет `python3`, затем `python`, и
  уважает `METRONOME_PYTHON` (например, venv). Команды профиля `full` работают на
  хостах, где `python3` нет в PATH (Windows/Git Bash).
- **`install.sh`.** Копирование хуков не маскирует сбой первого `tar` (временный
  файл вместо конвейера без `pipefail`); `uninstall` на терминале спрашивает
  подтверждение (`--yes`/`-y` пропускает, неинтерактивный запуск идёт без запроса);
  `status` показывает дрейф версии блока `AGENTS.md` относительно установленной.
- **Целостность dogfood.** `*.py` закреплён `eol=lf` в `.gitattributes` — на
  Windows `kit/tools/claim.py` больше не расходится с установленной копией.

### Managed block

Маркеры `metronome:begin` / `metronome:end` без изменений; diff управляемого
блока относительно 0.1.1 пуст.

### Известные ограничения 0.1.2

- Полный прогон тестов ~6 минут: каждый e2e-тест заново ставит kit и гоняет
  git-цикл. Ускорение (session-scoped шаблон установки) — следующий шаг.
- Кэш claim'ов в `status` — last-write-wins на устройство; свежесть даёт
  `task list` (осознанный дизайн, см. `COORDINATION.md`).

## 0.1.1 — 2026-12-11

Релиз доверия: закрыты P0 «вердикт ↔ squash» и честный first-run `standard/en`.

### Исправлено

- **Merge-гейт.** `merge` принимает ровно одну строку решения `APPROVE`/`REJECT`
  (`REJECT` приоритетен) и больше не считает `MERGED` при неудачном squash-commit.
- **Вердикт ↔ squash.** `merge` отклоняет коммиты после проверенного SHA, если они
  трогают не-`agents/` пути, и сверяет patch-id проверенного дифа с squash-дифом.
  Инвариант «что проверили, то и влили» теперь проверяется после squash.
- **`standard` first-run.** Документы не обещают `standard`/`lite` реестр, `dev-ids`,
  `COORDINATION.md` и `task take`; `start` при отсутствии карточек ведёт к `task new`.
- **REL-2.** Проверка релизов смотрит все теги `v*`, а не только тег на HEAD; legacy-тег
  без `CHANGELOG` должен быть явно описан в текущем `CHANGELOG`.
- **CI.** Удалён декоративный шаг shellcheck; проверка остаётся opt-in.

### Managed block

Без изменений: `AGENTS-BLOCK.md` и `AGENTS-BLOCK.ru.md` сохраняют маркеры
`metronome:begin` / `metronome:end`; diff управляемого блока относительно 0.1.0 пуст.

## 0.1.0 — 2026-12-10

Первый публичный срез: layout=2, профили, en/ru, CLI состояния и тестовый контур.

### Добавлено

- **layout=2 и ownership-map.** Установка раскладывает `.metronome/` на
  `core/`, `config/`, `state/`, `docs/<lang>/`; `update` перезаписывает только
  M-зону, U-файлы (`PROJECT.md`, `config/*`) и `state/` не трогает.
- **Профили `lite` / `standard` / `full`.** Свежая установка — `standard/en`;
  миграция старой раскладки — `full/ru`. Состав ядра, доков и шаблонов
  выбирается профилем.
- **Миграция layout 1 → 2.** Бэкап `.metronome.bak.<version>/`, перенос
  пользовательских данных и реестра, очистка старых путей; повторный `update`
  идемпотентен.
- **en/ru.** Канонический en-набор без кириллицы; ru — поддерживаемый перевод;
  ровно один `docs/<lang>` в установке.
- **CLI `metronome`.** `start`, `doctor`, `status`, `task`, `verdict`, `merge`,
  `lang`, `upgrade`; `state.json` schema=1 с атомарной записью, событиями и
  лимитом 20 записей.
- **Хуки.** `pre-push` читает `config/protected`; `prepare-commit-msg` —
  `config/device`; оба сохраняют fallback на legacy `git config metronome.*`.
- **Тесты и CI.** pytest-матрица стадий 0–5, статические проверки, e2e
  установки/хуков/реестра, GitHub Actions (Linux + Windows Git Bash).

### Изменено

- Позиционирование: metronome — фреймворк дисциплины; единственная
  распределённая механическая гарантия — CAS-взятие задачи; остальное —
  поручни и дисциплина. README/DESIGN синхронизированы.
- `uninstall` возвращает только то, что делал установщик, и честно перечисляет
  остатки методологии (ветка `claims`, `agents/`, локальные `metronome.*`,
  шимы).

### Diff управляемого блока `AGENTS.md`

```diff
 <!-- metronome:begin v0.1.0 -->
 ...
 - Hard rules: `.metronome/core/CORE.md`
 - Project specifics (commands, gates, hot files): `.metronome/PROJECT.md`
+
+<!-- metronome:profile-process -->
+- Process protocol: task cards, waves, and advisory verdicts — see
+  `.metronome/core/CORE.md` and `.metronome/PROJECT.md`.
+<!-- /metronome:profile-process -->
+
 - Never: `force-push`; delete protected branches; commit secrets or personal config;
   edit hot files unless you are the Orchestrator.
 <!-- metronome:end -->
```

Профиль `lite` не получает секцию `profile-process`; блок для `standard` и
`full` показывает протокол карточек, волн и рекомендательных вердиктов.

### Известные ограничения 0.1.0

- Тег `v0.1.0` указывает на `affb1ec` — коммит до этого среза; `CHANGELOG.md` в теге
  отсутствует. Следующий релиз — `v0.1.1` на HEAD после приёмки, без перестановки тега.
- `standard` (свежий дефолт) не содержит реестр `claims`: `task take/heartbeat/release/list`
  работают только с `full`. Это осознанный дизайн профилей; ядро описывает разницу.
- Демо-волна полного цикла (`task → verdict → merge`) пока не прогнана; dogfood
  покрывает install/update/uninstall, но не методологию на живых агентах.
- В 0.1.0 инвариант «что проверили, то и влили» при squash-merge не был обеспечен;
  исправлено в Unreleased (`merge` сверяет patch-id проверенного и squash-дифа).
- Shellcheck — opt-in (`METRONOME_SHELLCHECK=1`), в CI нет декоративного шага.
