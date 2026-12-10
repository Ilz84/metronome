# HANDOFF — состояние разработки metronome

> Дата: 2026-12-10. Для агента, продолжающего в новой сессии.
> Репозиторий: `/data/data/com.termux/files/home/play_ground/OPC_PROJECTS/metronome`.
> Ветка `main`; последний коммит и `origin/main` — `b2c148a` (`feat: layout 2, профили и state CLI (волны 2–6)`).
> **Не коммитить и не пушить без явной просьбы владельца.**

## 1. Что сделано в рабочем дереве (не закоммичено)

Поверх `b2c148a` финализированы волны 3–6. Изменения подготовлены к коммиту (staged), но коммит
не создавался. Основные группы:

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

`AGENTS.md` и `.metronome/` теперь отслеживаются (dogfood). `.metronome/.gitignore` исключает
`config/device` и `state/`; `config/device` на этой машине отсутствует — `doctor` ожидаемо
`NOT_READY` до создания идентичности устройства.

## 2. Проверки

Последний полный прогон (рабочее дерево, Termux, venv Python 3.14):

```sh
.venv/bin/pytest -q
# 71 passed, 3 skipped in 240.19s
```

Skip: T4.2 (verdict hook не реализован — вариант А), `ruff` и `shellcheck` не установлены.
Синтаксис: `sh -n install.sh`, `dash -n install.sh`, `sh -n kit/metronome`,
`python3 -m py_compile kit/tools/claim.py` — rc 0. Паритет: `python tests/parity.py --root .` — ok.

Окружение: глобального Python 3.12 нет, `uv sync --dev` на Termux падает; используется
существующий `.venv`. CI рассчитан на Linux/Windows Git Bash.

## 3. Важное про тег

- Локальный и удалённый тег `v0.1.0` указывает на **старый** коммит `affb1ec`, не на `b2c148a`
  и не на будущий коммит финализации. `CHANGELOG.md` описывает 0.1.0.
- Если делать новый коммит, тег останется на `affb1ec`; тест `REL-1` при этом проходит, но
  релизная семантика расходится с CHANGELOG. Решение о перестановке тега (и `push --force`
  тега) — только с явного одобрения владельца.

## 4. Следующие шаги

1. Просмотреть `git diff --cached` (все изменения staged; `CHANGELOG.md` и handoff — проверить).
2. Решить с владельцем: коммит, сообщение, судьба тега `v0.1.0`, push.
3. После коммита — прогнать `git status`, полный pytest, при возможности CI через `uv sync --dev`
   на Linux (ruff/shellcheck).
4. Опционально: T4.2 (verdict hook) — сейчас осознанно не реализован; тексты варианта А.
5. T6.2: сверить `review/rab.md` §4/§5 (дефекты закрыты тестами/кодом; §4.6 и multi-account —
   заявленные границы, не механизмы), обновить этот handoff при новых изменениях.

## 5. Полезные команды

```sh
# тесты
.venv/bin/pytest -q
# паритет en/ru
python tests/parity.py --root .
# dogfood-проверка (после создания .metronome/config/device)
.metronome/metronome doctor
# состояние установки
.metronome/metronome status
# обновление dogfood-установки (U/S сохраняются)
sh install.sh update .
```

Не удалять `.metronome/state/` и `config/device` при отладке; не коммитить `.venv`, `__pycache__`,
`state/`, `config/device`. Секретов в изменениях нет.
