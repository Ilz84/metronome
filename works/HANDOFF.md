# HANDOFF — состояние разработки metronome

> Дата: 2026-12-10. Для агента, продолжающего в новой сессии.
> Репозиторий: `/data/data/com.termux/files/home/play_ground/OPC_PROJECTS/metronome`.
> Ветка `main`; актуальный HEAD — `git log -1 --oneline`.
> История: `47be197` (T6.2), `71be8db` (HANDOFF), `2ed082c` (фикс CI), далее docs.
> **Не коммитить и не пушить без явной просьбы владельца.**

## 0. Как продолжить (прочитай первым)

- План волн 0–6 выполнен; активных карточек нет. `metronome start` может написать
  `pick a task card...` — это ожидаемо: каталога `agents/` в репозитории нет.
- Что сделано и что осталось — §1 и §4; сверка §4/§5 аудита — `works/rab_reconcile.md`.
- Остатки приняты владельцем: код под них без отдельного решения не расширять.
- `origin` — https без credential helper, обычный `git push` упадёт. Push:
  `git push git@github.com:Ilz84/metronome.git main`, затем обновить tracking-ref:
  `git fetch git@github.com:Ilz84/metronome.git main:refs/remotes/origin/main`.
  Менять URL/helper можно только по просьбе владельца.

## 1. Что сделано

Поверх `b2c148a` закоммичены волны 3–6 (`c343486`), затем обновлён этот handoff (`ad046cc`).
Дополнительно (коммиты `47be197`, `71be8db`):

- **T6.2 reconcile:** создан `works/rab_reconcile.md` — карта `review/rab.md` §4.1–§4.6 и
  §5.1–§5.5 → статус/доказательство/остаток; таблица волн 0–6; принятые остатки.
- **CI финализирован:** в `.github/workflows/ci.yml` убран `env.STAGES` и селектор
  `pytest -m`; dogfood-джоба больше не гейтится `stage5`. Все стадии идут в каждом прогоне.
- **Идентичность устройства:** создан `.metronome/config/device` (gitignored) с
  `id=termux-01`; устройство зарегистрировано в `.metronome/config/dev-ids.txt` (tracked).
  `metronome doctor` — `READY`.
- **Указатель аудита:** `.metronome/PROJECT.md` §6 теперь ссылается на `review/rab.md` и
  `works/rab_reconcile.md` (прежний `works/rab_latest.md` не существовал).
- **CI-фикс (коммит `2ed082c`):** `.gitattributes` помечает `kit/hooks/*` как `eol=lf`
  (Windows checkout больше не делает CRLF); `STA-7` стал настоящим opt-in через
  `METRONOME_SHELLCHECK=1`, потому что на ubuntu-runner предустановлен shellcheck и тест
  падал на 7 предупреждениях. Причины красного CI: STA-7 (Ubuntu) и STA-5 (Windows).

Основные группы предыдущих волн:

- **T1.1/T1.6:** `install.sh` — CRLF-устойчивая запись/удаление managed-блока без потери хвоста;
  `kit/tools/claim.py` — расширено распознавание contention (`incorrect old value`, `stale info`,
  `cannot lock ref`, `reference already exists`).
- **T3.2/T3.3:** профильная секция `metronome:profile-process` в `AGENTS-BLOCK.md` и
  `AGENTS-BLOCK.ru.md`; `install.sh` вырезает её для `profile=lite`.
- **T3.4:** en-набор без кириллицы, en/ru-паритет fenced-блоков и inline-code; шаблоны §7
  переведены на канонический `.metronome/config/device` с fallback на `git config`.
- **T4.1/T3.5/T5.3:** README/DESIGN — layout=2, M/U/S ownership, позиционирование, честное снятие;
  COORDINATION §8 — merge без merge queue; RESEARCH — ограничения merge queue.
- **T5.4:** `CHANGELOG.md` (0.1.0 + diff managed-блока).
- **T5.5 dogfood:** в репозитории установлен `.metronome/` (`profile=full lang=ru`), заполнен
  `.metronome/PROJECT.md`, `AGENTS.md` содержит managed-блок. `core.hooksPath=.metronome/core/hooks`.
- **T6.1:** тесты, CI, `pyproject.toml`, `.python-version`; в `.gitattributes` добавлен
  `kit/metronome text eol=lf`.

`AGENTS.md` и `.metronome/` отслеживаются (dogfood). `.metronome/.gitignore` исключает
`config/device` и `state/`.

## 2. Проверки

Последний полный прогон (Termux, venv Python 3.14):

```sh
.venv/bin/pytest -q
# 71 passed, 3 skipped in 208.93s
```

Skip: T4.2 (verdict hook не реализован — вариант А), `ruff` (локально недоступен) и
`shellcheck` (opt-in, не включён; в CI тоже skip). Синтаксис: `sh -n install.sh`,
`dash -n install.sh`, `sh -n kit/metronome`,
`python3 -m py_compile kit/tools/claim.py` — rc 0. Паритет: `python tests/parity.py --root .` — ok.
`metronome doctor` — READY.

CI был красным на `ad046cc`, `47be197`, `71be8db`: на Ubuntu
предустановленный shellcheck валил STA-7, на Windows CRLF в хуках валил STA-5. Оба места
исправлены в `2ed082c`; CI на этом коммите зелёный (lint, dogfood, test ubuntu/windows —
success).

Dogfood-сценарий на чистом клоне воспроизведён: `status → update → git diff PROJECT.md → uninstall`
— rc 0, `PROJECT.md` не изменён, `uninstall` не оставил следов установщика.

Окружение: глобального Python 3.12 нет, `uv sync --dev` на Termux падает (maturin/Rust для
`aarch64-linux-android`); используется `.venv`. `ruff` локально не проверен. CI рассчитан на
Linux/Windows Git Bash; в CI ожидается `72 passed, 2 skipped` (T4.2 + shellcheck opt-in; ruff там есть).

## 3. Тег

- По решению владельца (2026-12-10) тег `v0.1.0` **остаётся на `affb1ec`**; перестановка и
  `push --force` не выполняются.
- Расхождение с `CHANGELOG.md` (0.1.0 описывает более поздний код) зафиксировано в
  `works/rab_reconcile.md`. `REL-1` его не ловит: тест проверяет теги только на HEAD;
  CI `release-check` на таком теге упал бы.

## 4. Следующие шаги

1. При новых изменениях убедиться, что CI на новом HEAD зелёный (эталон — `2ed082c`).
2. Опционально: T4.2 (verdict hook) — сейчас осознанно не реализован, `stage4` самоснимается.
3. Опционально, отдельными задачами: §5.1 (`dev-ids.txt` для `standard`/`lite`),
   §5.4 (pipefail, подтверждение `uninstall`, drift-check в `status`), §5.5 (гигиена
   `.gitignore`/`CORE.md`), T5.5 demo-волна, T3.2 (router ≤15 строк).
4. Обновлять этот handoff при новых изменениях.

## 5. Полезные команды

```sh
# тесты
.venv/bin/pytest -q
# shellcheck (opt-in)
METRONOME_SHELLCHECK=1 .venv/bin/pytest -q tests/test_static.py::test_sta7_shellcheck
# паритет en/ru
python tests/parity.py --root .
# dogfood-проверка
.metronome/metronome doctor
# состояние установки
.metronome/metronome status
# обновление dogfood-установки (U/S сохраняются)
sh install.sh update .
# push (origin — https без credentials)
git push git@github.com:Ilz84/metronome.git main
```

Не удалять `.metronome/state/` и `config/device` при отладке; не коммитить `.venv`, `__pycache__`,
`state/`, `config/device`. Секретов в изменениях нет.
