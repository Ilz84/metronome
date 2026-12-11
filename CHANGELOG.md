# Changelog

Формат — [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/).
Версия установки фиксируется в `.metronome/manifest.txt`; тег `v<version>`
указывает на коммит релиза.

## Unreleased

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
