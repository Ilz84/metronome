# PROJECT.md — специфика проекта

> Этот файл — проектная зона `.metronome/`. Обновление kit'а его не трогает.
> Всё «жёсткое» ядро (AGENTS.md и docs/) ссылается сюда за конкретикой.

## 0. Это source-репозиторий

- Здесь живёт kit, а не потребительский проект: источник правды — `kit/`, `install.sh`
  и `works/HANDOFF.md`. `.metronome/` — dogfood-установка, вручную её не редактируй.
- `works/main_upd_plan.md` — историческая карта волн 0–6, а не текущий бэклог.
  Текущее состояние, порядок работ и известные ограничения — `works/HANDOFF.md`.
- Активных карточек нет; новая волна начинается с карточки `agents/<wave>/tasks/`.

## 1. О проекте

- **Название:** metronome
- **Назначение (одним абзацем):** фреймворк дисциплины для параллельной работы
  ИИ-агентов: волны, роли, карточки задач, вердикты и зоны записи плюс тонкий
  механический слой (CLI, хуки, best-effort реестр аренды на git-push CAS).
- **Аудитория/язык пользовательских строк:** владелец репозитория и его агенты;
  канон документации — английский, поддерживаемый перевод — русский.
- **Инварианты (что нельзя ломать):** `install.sh update` пишет только M-зону
  (`core/`, `docs/`, `metronome`, manifest); U-зона (`PROJECT.md`, `config/`) и
  S-зона (`state/`) не перезаписываются; ровно один `docs/<lang>`; en-набор без
  кириллицы; CLI всегда завершает вывод одной строкой `next:`.

## 2. Среда и команды (обязательные)

Опиши точные команды. Ядро запрещает агентам запускать что-либо вне этого списка.

- **Установка зависимостей:** `uv sync --dev` (на Termux без Python 3.12
  использовать существующий `.venv` с pytest).
- **Запуск/сборка:** не требуется (POSIX sh + Python stdlib).
- **Тесты:** `.venv/bin/pytest -q`
- **Линт/формат:** `ruff check .` (если доступен); `sh -n install.sh`,
  `dash -n install.sh`, `sh -n kit/metronome`.
- **Смоук/self-test:** `sh install.sh install <tmp-repo> profile=full lang=ru`
  и `.metronome/metronome doctor` в установленном репозитории.
- **Парс-проверка после записи файла:** `python3 -m py_compile kit/tools/claim.py`;
  для shell — `sh -n <file>`.

> Рантайм — POSIX sh и Python stdlib. Тесты — pytest через uv (или `.venv`).

## 3. Ветки и защита

- **Основная ветка:** main
- **Ветка-реестр задач:** claims
- **Защищённые ветки** (хук `.metronome/core/hooks/pre-push`): main claims
  (файл `.metronome/config/protected`, по одной ветке на строку; переходный
  фолбэк — `git config metronome.protected "main claims"`)
- **Схема веток задач:** `agent/<dev-id>/<task-id>-<topic>`

## 4. Врата приёмки (DoD)

Перечисли команды, которые должны быть зелёными до merge, и ожидаемый результат:

- [ ] `.venv/bin/pytest -q` → 0 failed (допустимы skip для недоступных ruff/shellcheck/T4.2)
- [ ] `.venv/bin/python tests/parity.py --root .` → `parity: ok`
- [ ] `sh -n install.sh && dash -n install.sh && sh -n kit/metronome` → rc 0
- [ ] `python3 -m py_compile kit/tools/claim.py` → rc 0
- [ ] `.metronome/metronome doctor` → READY (после настройки `config/device`)
- [ ] зелёный CI (`.github/workflows/ci.yml`)

## 5. Горячие файлы (правит только Оркестратор)

- `install.sh`
- `kit/metronome`
- `kit/hooks/pre-push`, `kit/hooks/prepare-commit-msg`
- `AGENTS-BLOCK.md`, `AGENTS-BLOCK.ru.md`
- `VERSION`, `CHANGELOG.md`

## 6. Бэклог и планы

- **Историческая карта волн 0–6:** `works/main_upd_plan.md` (не текущий бэклог)
- **Аудит:** `review/rab.md`; **сверка T6.2:** `works/rab_reconcile.md`
- **Состояние и следующий шаг:** `works/HANDOFF.md` (читать первым при продолжении)
- **Где живут карточки задач:** `agents/<wave>/tasks/<task-id>.md`
  (сейчас активных карточек нет: новая волна начинается с карточки)
- **Где живут вердикты:** `agents/<wave>/verdicts/<task-id>.md`

## 7. Реестр устройств

- Файл: `.metronome/config/dev-ids.txt` (заведи свой id до первой работы).
- На устройстве: `.metronome/config/device` (`id=`, `email=`); переходный fallback —
  `git config metronome.devId/email`.
