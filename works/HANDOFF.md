# HANDOFF — состояние и порядок работ

> Дата: 2026-12-11. Для агента, впервые открывшего репозиторий.
> Репозиторий: `/data/data/com.termux/files/home/play_ground/OPC_PROJECTS/metronome`.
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

**Осталось:**

1. **Опционально / осознанно отклонить.** T4.2 verdict hook — отклонить
   (advisory); router ≤15 строк — косметика. Новые изменения = код + тест.
2. **Оптимизация (следующий проход).** Ускорение валидации (session-scoped шаблон
   установки вместо повторного `install.sh` в каждом e2e — полный прогон вырос до
   ~7.5 мин); обзор доски волны (`tasks`+`claims`+`verdicts`) в `start/status`
   вместо ручного чтения карточек; при желании — сжать recurring-блок.

## 5. Известные ограничения (не прятать)

- Теги: `v0.1.0` → `affb1ec` (legacy, без `CHANGELOG` в теге; пробел описан в
  текущем `CHANGELOG`), `v0.1.1` → `b7c0eab`, `v0.1.2` → `3a1edd5` (на HEAD).
  `REL-2` проверяет согласованность каждого `v*`-тега.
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
- На Termux полный pytest может превышать 60-секундные таймауты отдельных тестов;
  это флейк окружения, а не продуктовый дефект (повтор одиночного теста проходит).
- `/_t*/` убран из `.gitignore`; `CORE.md` не содержит host-specific строк.

## 6. Гейты и команды

```sh
# тесты
.venv/bin/pytest -q
# паритет en/ru
.venv/bin/python tests/parity.py --root .
# синтаксис
sh -n install.sh && dash -n install.sh && sh -n kit/metronome
python3 -m py_compile kit/tools/claim.py
# dogfood
.metronome/metronome doctor
.metronome/metronome status
# синхронизация dogfood после правок kit/
sh install.sh update .
# shellcheck (opt-in)
METRONOME_SHELLCHECK=1 .venv/bin/pytest -q tests/test_static.py::test_sta7_shellcheck
# push (origin — https без credentials)
git push git@github.com:Ilz84/metronome.git main
```

DoD волны: `pytest` 0 failed; parity ok; синтаксис rc 0; `doctor` READY; CI зелёный;
нет висячих путей; правило живёт в одном месте.

**Последняя проверка (2026-12-11, релиз `v0.1.2`, коммит `3a1edd5`):** `pytest` —
84 passed, 2 skipped (454.58 с; скипы: opt-in T4.2, shellcheck); `parity.py` — ok;
`sh -n`/`dash -n`/`py_compile` — rc 0; `ruff` — All checks passed.
`doctor` — NOT_READY на этом хосте: нет `.metronome/config/device` (per-device,
намеренно не коммитится) и нет `python3` в PATH (реестр — предупреждение). Это
честное состояние холодного клона, а не дефект. Кириллицы в `kit/**/en` нет.
Полный прогон растёт (~7.5 мин) — ускорение вынесено в следующий проход (§4).

## 7. Ограничения работы

- Горячие файлы правит только Оркестратор: `install.sh`, `kit/metronome`,
  `kit/hooks/pre-push`, `kit/hooks/prepare-commit-msg`, `AGENTS-BLOCK*.md`,
  `VERSION`, `CHANGELOG.md`.
- Не удалять `.metronome/state/` и `config/device` при отладке; не коммитить `.venv`,
  `__pycache__`, `state/`, `config/device`.
- Не менять URL/credential helper git без просьбы владельца; push только по ssh.
- Секретов в изменениях нет.

## 8. Обновление этого файла

При закрытии волны: обнови §3 (что стало правдой), §5 (что осталось), §4 (следующий
шаг) и §6 (последние проверки). Не превращай файл в журнал: история — в git.
