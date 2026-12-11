# HANDOFF — состояние и порядок работ

> Дата: 2026-12-11. Для агента, впервые открывшего репозиторий.
> Репозиторий: этот клон (путь зависит от устройства/хоста; источник правды — файлы).
> Ветка `main`; актуальный HEAD — `git log -1 --oneline`.
> **Не коммитить, не пушить и не двигать теги без явной просьбы владельца.**

## 0. Прочитай первым

Это **source-репозиторий kit'а**, а не потребительский проект. Порядок чтения:

1. Преамбула `AGENTS.md` — ценности и источник правды.
2. Этот файл — состояние и порядок следующих работ.
3. `.metronome/PROJECT.md` — команды, врата, горячие файлы.
4. `kit/docs/en/CORE.md` (канон) — правила ядра; `kit/docs/ru/CORE.md` — перевод.

`works/main_upd_plan.md` — **историческая карта** волн 0–6, не текущий бэклог.
`works/spec_*.md` — архив спек; открывай только по конкретной задаче.
`.metronome/` — dogfood-установка: вручную не редактируй. После правок `kit/`
выполни `sh install.sh update .`.

Локальный указатель возобновления (deepwork, в `.gitignore`, не коммитится):
`.slim/deepwork/metronome-main-upd/progress.md` — состояние проходов и следующий шаг.

## 1. Ценности (кратко)

- **Методология долговечнее реестра.** Реестр — заменяемый backend; ценность — дисциплина.
- **Честность важнее обещаний.** Механизм, поручень и дисциплина называются своими именами.
- **Один владелец, N устройств, M агентов.** Multi-account — вне scope.
- **Английское ядро — канон**, `ru` — поддерживаемый перевод.
- **Простота.** Одна правда живёт в одном месте; новые спеки не больше, чем нужно.

Подробно: `README.md` («Для кого», «Механизм и дисциплина») и `DESIGN.md`.

## 2. Где что лежит

- `kit/` — распространяемое ядро (canonical en); `install.sh` — установщик (POSIX sh).
- `.metronome/` — dogfood-установка этого репозитория (`profile=full lang=ru`).
- `review/rab.md` — исходный аудит; `works/rab_reconcile.md` — сверка §4/§5 на момент T6.2.
- `tests/` + `.github/workflows/ci.yml` — гейты; `VERSION`, `CHANGELOG.md` — релиз.

## 3. Текущее состояние

Волны 0–6 структурно закрыты, но не все их критерии выполнены; остатки перечислены
в §5. Приёмка T6.2 была самоприёмкой, поэтому следующие шаги начинаются с
восстановления доверия к релизу и с реального прогона методологии.

Проход наведения порядка (2026-12-11) приводит документы к реальности:

- `AGENTS.md` получил user-owned преамбулу: source-репозиторий, ценности, источник
  правды, запрет ручной правки `.metronome/`.
- `works/main_upd_plan.md` помечен как историческая карта; этот файл — оперативный.
- Профильные документы больше не обещают `standard`/`lite` того, чего в них нет:
  `dev-ids.txt`, `COORDINATION.md`, `claim.py`, `task take` — только `full`.
- Убрана host-specific строка про `write` из `CORE.md`; `COORDINATION.md` знает rc 3
  (`contended`); `DESIGN.md` больше не называет ручную git-процедуру каноном.
- `metronome start` при отсутствии карточек предлагает создать карточку, а не искать
  несуществующий каталог.
- Merge-гейт больше не принимает вердикт с `REJECT`; неудачный squash-commit не даёт
  ложный `MERGED`.
- Вердикт привязан к содержимому: `merge` отклоняет коммиты после проверенного SHA,
  если они трогают не-`agents/` пути, и сверяет patch-id проверенного дифа с
  squash-дифом. Инвариант «что проверили, то и влили» проверяется после squash.
- `REL-2` проверяет все теги `v*`, а не только тег на HEAD; legacy-тег без `CHANGELOG`
  обязан быть описан в текущем `CHANGELOG`. `DOC-3` проверяет first-run `standard/en`.
- В CI убран декоративный шаг shellcheck (он ничего не запускал); shellcheck остаётся
  opt-in через `METRONOME_SHELLCHECK=1`.

Проход 3 (2026-12-11) закрыл релиз и доказательство методологии:

- `v0.1.1` создан на `b7c0eab` и запушен; `v0.1.0` остался на `affb1ec`.
- Demo-волна проведена целиком: карточка `agents/demo/tasks/t1.md`, claim,
  ветка `agent/termux-01/t1`, коммит `337423a`, независимый oracle-вердикт
  APPROVE, merge `c99f9ac`, release, ветка удалена; в `state.json` есть событие
  `MERGED`, реестр пуст. Dogfood больше не формальный.
- Правка demo: `check_block_pairing` отклоняет `end` без `begin`, дубликаты и
  `end` раньше `begin`; тесты BLK-U2/U3/U4.

Проход v0.1.2 (2026-12-11) закрыл долг честности установщика и зарелизен:

- `v0.1.2` выпущен на `3a1edd5` и запушен. Проверка, запись и удаление
  управляемого блока `AGENTS.md` сведены к одной канонической семантике
  (`block_report`): отступ у `BEGIN`, хвост прозы у `END`, `BEGIN`+`END` в одной
  строке и дрейф отклоняются с бэкапом; хвостовые пробелы после `END`
  нормализуются при записи. При снятии полу-блок оставляется с предупреждением,
  а `uninstall` доводится до конца с отчётом остатков. Тесты BLK-U5..U9.
- `verdict new` пишет реальную ветку (порядок подстановок исправлен, добавлен
  флаг `--branch`, ветка выводится из `git branch --contains <sha>`) — без
  фантомного плейсхолдера; доказано ассертами в `test_cli1_full_cycle`.
- CLI реестра уважает `METRONOME_PYTHON` (venv/standalone): `full`-команды
  работают на хостах без `python3` в PATH (Windows/Git Bash).
- `install.sh`: `tar` без маскировки сбоя (временный файл вместо конвейера без
  `pipefail`); `uninstall` подтверждает на TTY (`--yes`/`-y`); `status` показывает
  дрейф версии блока. `.gitattributes` закрепляет `*.py eol=lf` — устранён
  dogfood-дрейф `kit/tools/claim.py`.

Проход v0.2.0 (2026-12-11) дал координацию и скорость и зарелизен:

- `v0.2.0` выпущен и запушен (тег на коммите релиза). CLI получил read-only
  команду `board`: обзор волны — по каждой задаче `[open]`/`[reviewed]`/`[claimed]`,
  итог «волн/задач/вердиктов/открытых», для `full` — строка кэша claim'ов, и `next:`;
  `start` печатает компактную строку `board:`. Тесты — `tests/test_board.py`.
- Тест-контур ускорен: session-scoped кэш свежей установки в `tests/conftest.py`
  (update/legacy/отказ по маркерам/чужой `core.hooksPath` — по-прежнему через
  настоящий `install.sh`). Полный прогон ~7.5 → ~6.9 мин без ослабления проверок.
- В бэклог идей добавлен единый дашборд проекта (`§4` ниже и `DESIGN.md` §8).

Проход v0.2.1 (2026-12-11) — честность ввода/вывода (патч после gate v0.2.0):

- Подстановки в карточках/вердиктах экранируются (`sed_esc`): `--zone`/`--role`,
  имя ветки и dev-id с `&`, `|`, `\` рендерятся буквально; `|` в зоне больше не даёт
  `sed: unknown option to s` и не рвёт строку `next:`.
- `metronome status` берёт версию/профиль/язык/раскладку из манифеста (истина), а не
  из устаревшего `state.json`; при расхождении печатает пометку про кэш и `doctor`.
- `start`/`board` в `standard`/`lite` ведут к карточке и её зоне записи, а не к
  недоступному `task take`; шапки хуков указывают реальный `.metronome/core/hooks/`.
- Тесты CLI-7/8/9 в `tests/test_cli_cycle.py`. По gate v0.2.0 следующая крупная
  стадия — реальная многогентная волна (≥2 устройств) + CLI-уровневые multi-device
  тесты (ядро «M агентов» проверено пока только на слое `claim.py`).

Проход v0.2.2 (2026-12-11) — координация устройств доказана на уровне CLI:

- `tests/test_cli_cycle.py`: `md1` (гонка `task take` — один `CLAIMED`, второй
  `HELD_BY_OTHER` rc2), `md2` (takeover просроченного lease с подсказкой resume),
  `md3` (сериализация двух merge на одном remote: второе устройство интегрирует
  результат первого; повторный merge → `ALREADY_MERGED`). Плюс видимость чужих
  claim'ов в `task list`/`board`.
- `COORDINATION.md` (en/ru): пошаговый проход по двум устройствам.
- Продуктовый код не менялся: стадия доказывает и документирует обещание «M агентов».

Проход v0.2.2+CI (2026-12-11) — CI приведён к зелёному:

- `.github/workflows/ci.yml`: джоб `test` теперь `actions/checkout` с `fetch-depth: 0`
  (тянет теги). Без них `REL-2` падал на обоих раннерах («expected at least one release
  tag»): `actions/checkout` по умолчанию теги не тянет. Доказательство — прогон №20 на
  `09f17f9`: `test (ubuntu-latest)` и `test (windows-latest)` — success.
- `CHANGELOG.md` — запись в `Unreleased` (инфраструктурная правка, нового тега нет).

Проход «честные врата и точная доска» (2026-12-11, коммит `8ddda97`):

- `release-check` больше не мёртв: `on.push` включает `tags: ['v*']`, push тега
  запускает workflow. `test_sta9_release_check_trigger` фиксирует триггер.
- `merge`: `ALREADY_MERGED` проверяется до требования ветки, поэтому повторная
  команда после merge (HEAD на базе вне `agent/*`) не требует `--branch`; шаблонный
  плейсхолдер решения даёт «decision is not filled», а не ложный REJECT. Доказано в
  `md3` (без `--branch`) и `CLI-10`.
- `board`: заполненный вердикт — `[approved]`/`[rejected]`; `next:` выбирается по
  решению (merge approved → разбор rejected → заполнить pending → закончить claimed).
  Доказательство — `BRD-5`.
- Dogfood синхронизирован (`sh install.sh update .`); реальный `board` теперь видит
  demo-вердикт как `[approved]`.

Проход «машинный дашборд» (2026-12-11, коммит `b0cfa68`, запушен):

- `metronome board --json` — read-only снимок: `version`/`profile`/`lang`, волны и
  задачи (`approved`/`rejected`/`pending`/`claimed`/`open`, owner+branch claim'а),
  сводные счётчики, кэш claim'ов (`full`) и `next`. `next` вычисляется общей
  функцией `board_next`, поэтому человеческий и машинный вывод не расходятся.
- `--json` — документированное исключение из «последняя строка — `next:`»: stdout
  чистый JSON, действие лежит в поле `next`. Неизвестный флаг — rc 64. Исключение
  зафиксировано в каноническом `works/spec_cli.md` (§3.3/§3.4/§5.2), а не только
  в README/HANDOFF.
- Доказательство — `tests/test_board.py::test_board_json_empty` (BRD-6),
  `test_board_json_reports_all_states` (BRD-7: все пять состояний, счётчики,
  claim `mine`+branch) и `test_board_rejects_unknown_flag` (BRD-8). Human-вывод
  не менялся.

Точные результаты проверок — в §6.

## 4. Порядок следующих работ

Правило: **одна волна = карточка + вердикт другой роли + зелёные гейты + обновление
этого файла.** Не начинай шаг N+1, пока шаг N не принят. Не переставляй шаги без
причины, записанной здесь.

**Закрыто в pass 2 (2026-12-11), не переделывать:**

- ✅ **Вердикт ↔ squash (rab §13/Ф0.6).** `merge` отклоняет не-`agents/` коммиты
  после проверенного SHA и сверяет patch-id проверенного дифа с squash-дифом.
  Доказательство: `tests/test_cli_cycle.py::test_cli6_merge_rejects_code_after_verdict`,
  happy path — `test_cli1_full_cycle`.
- ✅ **First-run `standard/en`.** Документы профилей честны, `start` ведёт к `task new`,
  `task take` даёт явный rc 4. Доказательство: `tests/test_docs_integrity.py::test_doc3_standard_en_first_run_is_honest`.
- ✅ **REL-2.** Все теги `v*` проверяются на согласованность `VERSION`/`CHANGELOG`;
  legacy-пробел `v0.1.0` описан в `CHANGELOG`. Доказательство:
  `tests/test_release_integrity.py::test_rel2_tags_are_honest`.

**Закрыто в pass 3 (2026-12-11), не переделывать:**

- ✅ **Доверие к релизу.** `v0.1.1` поставлен на `b7c0eab` и запушен; `v0.1.0`
  остался на `affb1ec`; `REL-2` проходит (legacy-пробел описан в `CHANGELOG`).
- ✅ **Demo-волна.** Полный цикл `task new → take → verdict → merge → release`
  на реальной правке; независимый oracle APPROVE; merge `c99f9ac`; ветка удалена.
  Доказательство: `agents/demo/**` в истории, событие `MERGED` в `state.json`,
  `tests/test_block_markers.py` (BLK-U2/U3/U4), полный набор 78 passed.

**Закрыто в v0.1.2 (2026-12-11), не переделывать:**

- ✅ **Единая семантика маркеров.** `block_report` — одна каноничность для
  check/write/remove; дрейф/дубликаты/same-line отклоняются с бэкапом, хвостовые
  пробелы `END` нормализуются; полу-блок при снятии оставляется с отчётом. Тесты:
  `tests/test_block_markers.py` (BLK-U5..U9).
- ✅ **`verdict new` — реальная ветка.** Плейсхолдер больше не остаётся.
  Доказательство: ассерты ветки в `tests/test_cli_cycle.py::test_cli1_full_cycle`.
- ✅ **Детект `python`.** `METRONOME_PYTHON` override; conftest задаёт его — 6
  CLI-тестов зелёные на хосте без глобального `python3`.

**Закрыто в v0.2.0 (2026-12-11), не переделывать:**

- ✅ **Обзор доски волны.** `board` (read-only) плюс строка `board:` в `start`.
  Доказательство — `tests/test_board.py`.
- ✅ **Ускорение валидации.** Session-scoped кэш свежей установки в
  `tests/conftest.py`; полный прогон ~7.5 → ~6.9 мин, 88 passed / 2 skipped.

**Закрыто в v0.2.2 (2026-12-11), не переделывать:**

- ✅ **Многогентная координация на уровне CLI.** `md1`/`md2`/`md3` в
  `tests/test_cli_cycle.py` — гонка за задачу, takeover просроченного lease,
  сериализация двух merge с двух устройств; `COORDINATION.md` (en/ru) описывает
  проход. Это доказательство обещания «M агентов» (раньше — только слой `claim.py`).

**Закрыто в проходе «честные врата и точная доска» (2026-12-11):**

- ✅ **`release-check` достижим.** `on.push` включает `tags: ['v*']`;
  `test_sta9_release_check_trigger` не даст триггеру снова отвалиться.
- ✅ **`ALREADY_MERGED` вне `agent/*`.** Проверка идёт до требования ветки; повторный
  `merge` без `--branch` отвечает `ALREADY_MERGED`. Доказательство — `md3`.
- ✅ **Решение вердикта в `board`.** `[approved]`/`[rejected]`/`[reviewed]` (pending);
  `next:` соответствует решению; недозаполненный вердикт в `merge` — «not filled»,
  не ложный REJECT. Доказательство — `BRD-5`, `CLI-10`.

**Закрыто в проходе «машинный дашборд» (2026-12-11):**

- ✅ **Машинный срез единого дашборда.** `board --json`: все волны/задачи/состояния,
  счётчики и claims одним JSON-снимком; `BRD-6`, `BRD-7`. Человеческий агрегат и
  внешний рендер остаются возможным продолжением, не обязательством.

**Осталось:**

1. **Опционально / осознанно отклонить.** T4.2 verdict hook — отклонить
   (advisory); router ≤15 строк — косметика. Новые изменения = код + тест.
2. **Дальнейшая оптимизация (по надобности).** Тяжёлые e2e (`test_cli_cycle`)
   доминируют по времени; при желании — сжать recurring-блок (косметика).
3. **Дальше (на выбор владельца):** (a) **фича** — человеческий агрегированный
   обзор поверх `board --json` (например, отдельная строка approved/rejected или
   внешний рендер); (b) **мелкая правка** — пустой `board` без карточек/claims уже
   корректен; (c) косметика.

**Доказано на уровне CLI (v0.2.2):** обещание «M агентов» — раньше только слой
`claim.py`; теперь `tests/test_cli_cycle.py` (`md1`/`md2`/`md3`).

**Идеи для разработки (бэклог, не приоритет):**

- **Единый дашборд проекта.** Машинный срез уже есть: `board --json` отдаёт волны,
  задачи, состояния, счётчики и claims. Возможное продолжение — человеческий
  агрегированный обзор (approved/rejected отдельной строкой) или внешний рендер
  поверх этого JSON.

## 5. Известные ограничения (не прятать)

- Теги: `v0.1.0` → `affb1ec` (legacy, без `CHANGELOG` в теге; пробел описан в
  текущем `CHANGELOG`), `v0.1.1` → `b7c0eab`, `v0.1.2` → `3a1edd5`, `v0.2.0` →
  `c5db574`, `v0.2.1` → `6671ce3`, `v0.2.2` → `a4305ed`. `REL-2`
  проверяет согласованность каждого `v*`-тега.
- `standard` по умолчанию **не содержит реестра**: `task take/heartbeat/release/list`
  требуют `full`. Это осознанный дизайн, теперь честно описанный в доках.
- Demo-волна есть (`agents/demo/**`, merge `c99f9ac`), но это одна волна; полный
  цикл проверен, популяция агентов — нет. Dogfood остаётся стендом, не витриной.
- Маркеры блока сведены к одной канонической семантике в `v0.1.2`
  (`tests/test_block_markers.py` BLK-U5..U9); плейсхолдер ветки в `verdict new`
  исправлен; дрейф версии блока виден в `status`; `--yes` у `uninstall`.
- `task release` уже чистит кэш claim'ов сразу (`claims_mine_remove` +
  `claims_others_remove` + `state_write`); прежняя оговорка HANDOFF была устаревшей.
- Инвариант «вердикт ↔ squash» обеспечен patch-id-сверкой; при конфликтах/base-дрейфе
  `merge` останавливается и требует ручного разбора (это безопасный отказ).
- Shellcheck — opt-in; в CI нет притворного шага.
- `release-check` теперь запускается на push тега (`tags: ['v*']`); джоб `test`
  тянет теги (`fetch-depth: 0`) — от этого зависит `REL-2`.
- На Termux полный pytest может превышать 60-секундные таймауты отдельных тестов;
  это флейк окружения, а не продуктовый дефект (повтор одиночного теста проходит).
- `/_t*/` убран из `.gitignore`; `CORE.md` не содержит host-specific строк.
- `board` — read-only обзор волны (без сети); запись состояния и реестр остаются
  за `task`/`verdict`/`merge`. Вердикт показывается как `[approved]` / `[rejected]`;
  пустой шаблон — `[reviewed]` (решение не заполнено), и `next:` это учитывает.
  `board --json` — машинный срез того же состояния (claims только из кэша, без
  сетевого `task list`). Это единственное исключение из «последняя строка — `next:`»:
  JSON кладёт действие в поле `next`.
- Повторный `merge` теперь отвечает `ALREADY_MERGED` и вне `agent/*` (без
  `--branch`); проверка идёт до требования ветки. Это закрывает прежнюю оговорку.
  Следствие: если вердикт уже влитой задачи позже переписать в REJECT, повторный
  `merge` всё равно ответит `ALREADY_MERGED` (записи нет, но и пересмотра нет).
- `ALREADY_MERGED` по-прежнему ищет subject `merge(<tid>)`; subject вида
  `re-merge(t1)` даст ложное срабатывание (не новый дефект, но кандидат в follow-up).
- Регекс строки решения дублируется в `verdict_decision` и `cmd_merge`; при смене
  формата шаблона править в двух местах (кандидат на общий helper).
- `release-check` запускается на push тега, но вместе с ним GitHub гоняет полный
  matrix `test` (ubuntu+windows) — рост CI-минут; осознанная цена честных врат.

## 6. Гейты и команды

```sh
# окружение (один раз; на Windows/Git Bash venv создаётся сам через uv)
uv sync --dev                 # либо просто `uv run …` создаст .venv

# тесты — путь к venv зависит от ОС (этот хост — Windows/Git Bash):
.venv/Scripts/pytest.exe -q   # Windows / Git Bash
# .venv/bin/pytest -q         # POSIX
# паритет en/ru
.venv/Scripts/python.exe tests/parity.py --root .   # (на POSIX: .venv/bin/python)
# синтаксис
sh -n install.sh && dash -n install.sh && sh -n kit/metronome
.venv/Scripts/python.exe -m py_compile kit/tools/claim.py   # (на POSIX: python3)
# dogfood
.metronome/metronome doctor
.metronome/metronome status
# синхронизация dogfood после правок kit/
sh install.sh update .
# shellcheck (opt-in)
METRONOME_SHELLCHECK=1 .venv/Scripts/pytest.exe -q tests/test_static.py::test_sta7_shellcheck
# push (remote origin = https://github.com/Ilz84/metronome; на этом хосте HTTPS
# не имеет credentials — используем SSH-URL, не меняя origin)
git push git@github.com:Ilz84/metronome.git main && git fetch origin
```

DoD волны: `pytest` 0 failed; parity ok; синтаксис rc 0; `doctor` READY; CI зелёный;
нет висячих путей; правило живёт в одном месте.

**Последняя проверка (2026-12-11, коммит `b0cfa68`, запушен):**
`pytest` — 100 passed, 2 skipped (322.82 с; скипы: opt-in T4.2 и shellcheck).
`parity.py` — ok; `sh -n`/`dash -n` (install.sh + kit/metronome) — rc 0;
`py_compile kit/tools/claim.py` — rc 0; `git diff --check` — rc 0; `ruff` — проходит
в общем прогоне (STA-3). `doctor` — READY (`v0.2.2 profile=full lang=ru`).
`board` — `demo/t1 [approved]`; `board --json` парсится как JSON (волны, счётчики,
claims, next). Кириллицы в `kit/**/en` нет. Коммит `b0cfa68`, `origin/main`
синхронизирован.

## 7. Ограничения работы

- Горячие файлы правит только Оркестратор: `install.sh`, `kit/metronome`,
  `kit/hooks/pre-push`, `kit/hooks/prepare-commit-msg`, `AGENTS-BLOCK*.md`,
  `VERSION`, `CHANGELOG.md`.
- Не удалять `.metronome/state/` и `config/device` при отладке; не коммитить `.venv`,
  `__pycache__`, `state/`, `config/device`.
- Не менять URL/credential helper git без просьбы владельца. Реальный remote
  `origin` — HTTPS (`https://github.com/Ilz84/metronome`); push: `git push origin main`.
  Прежняя строка про «push только по ssh» устарела.
- Секретов в изменениях нет.

## 8. Обновление этого файла

При закрытии волны: обнови §3 (что стало правдой), §5 (что осталось), §4 (следующий
шаг) и §6 (последние проверки). Не превращай файл в журнал: история — в git.
