# Changelog

Формат — [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/).
Версия установки фиксируется в `.metronome/manifest.txt`; тег `v<version>`
указывает на коммит релиза.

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
