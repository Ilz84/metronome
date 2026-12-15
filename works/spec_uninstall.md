# spec — простой и автоматический uninstall (implemented)

> Статус: **implemented** (2026-12-15) — см. `CHANGELOG.md` `## Unreleased`,
> `tests/test_uninstall.py` (UNI-1..12), `install.sh`, `kit/metronome`.
> Цель: снятие metronome должно быть таким же простым и безпроблемным, как
> установка: одна команда, идемпотентно, без ручного поиска путей и без
> интерактивных сюрпризов в скриптах/CI.

## 1. Что есть сегодня (факты)

- **Проект:** `sh <kit>/install.sh uninstall [target] [--yes]` снимает M-зону
  (`.metronome/core`, `docs`, `metronome`, `manifest.txt`), убирает блок из
  `AGENTS.md`, возвращает `core.hooksPath`; U/S (`PROJECT.md`, `config/`,
  `state/`, `agents/`) сохраняет. Тесты LIF-1/LIF-6.
- **Глобальный инструмент:** команды снятия нет. Чтобы удалить, пользователь
  вручную делает `rm ~/.local/bin/metronome` и
  `rm -rf ~/.local/share/metronome` и чистит строку `PATH` в профиле.
- **Диспетчер:** `uninstall` вне проекта — `unknown tool command`, внутри
  проекта — проброс в CLI, но у CLI такой команды нет (`usage_error`).
  Итог: единственный путь — знать путь к чек-ауту kit или кэшу.

## 2. Целевой UX

```sh
# снять артефакт проекта (из любого места проекта)
$ metronome uninstall
metronome: uninstalled from /path/project
  removed: .metronome/{core,docs,metronome,manifest.txt}, AGENTS.md block
  kept:    PROJECT.md config/ state/ agents/
next: git add -A && git commit -m "chore: remove metronome"

# снять сам инструмент (машина)
$ metronome selfuninstall
metronome: tool removed
  removed: ~/.local/bin/metronome, ~/.local/share/metronome
  kept:    project installs (they are self-contained)
  PATH:    remove the ~/.local/bin line from your shell profile (if added)
next: "-"
```

- `metronome uninstall [target] [--yes]` — артефакт проекта; target по
  умолчанию — корень git-репо (как у `install`). Внутри проекта диспетчер
  может просто выполнить кэшированный `install.sh uninstall`.
- `metronome selfuninstall [--yes]` — только инструмент: диспетчер + кэш.
  Проекты не трогает; строка `PATH` не переписывается (только печатается,
  какой файл профиля поправить).
- `sh install.sh --global --uninstall [--yes]` — офлайн/чек-аутный эквивалент,
  который вызывает диспетчер (одна реализация, без дублирования).

## 3. Требования (простота / автоматизм / безопасность)

- **Идемпотентность:** повторный запуск — `already uninstalled`, rc 0.
- **Non-TTY:** без `--yes` не висеть; дефолт — продолжить (снятие обратимо
  через git/переустановку, U/S сохраняются), напечатать что удалено. На TTY —
  один вопрос `y/N`; `--yes` его пропускает. Никаких `read` без `|| true`.
- **Безопасность удаления:** удалять только известные пути; `METRONOME_SHARE`
  и `METRONOME_BIN` валидировать (не пустые, не `/`, не `$HOME`); `rm -rf`
  только по конкретным каталогам; никогда не трогать `agents/`, `PROJECT.md`,
  `config/`, `state/`, remotes, чужие `kit/`.
- **Понятный откат:** после снятия артефакта печатать `git status`-подсказку;
  после `selfuninstall` — как поставить заново (`bootstrap.sh`).
- **Никаких сетевых вызовов.**
- **Один код:** проектное снятие — существующий `do_uninstall`; глобальное —
  новая ветка в `install.sh`; диспетчер только вызывает кэшированный скрипт.

## 4. Работы и приёмка

1. `kit/metronome`: `cmd_uninstall` (проект) и `cmd_selfuninstall` (инструмент);
   help/dispatch; один `next:`.
2. `install.sh`: `--global --uninstall`; общий помощник удаления диспетчера и
   кэша; те же проверки, что у `do_uninstall`.
3. Диспетчер: `uninstall` и `selfuninstall` в tool-наборе (работают и внутри, и
   вне проекта); `uninstall` по умолчанию берёт корень git-репо.
4. Тесты `tests/test_uninstall.py` (UNI-*): проект снимается и оставляет U/S;
   повторный запуск rc0; non-TTY не виснет; `selfuninstall` удаляет только
   инструмент и не ломает проектный `.metronome/metronome`; env- guard
   (`METRONOME_SHARE=/` отвергается); реальный `~/.local` не трогается.
5. Docs: `SETUP` en/ru (paired, parity), README RU/EN, CHANGELOG; HANDOFF.
6. Гейты: полный `pytest`, parity, STA-1/8/10, DOC-1, `doctor` dogfood.

## 5. Вне scope

- Удаление git-истории, веток, тегов, remotes.
- Снятие на других устройствах (каждое снимает локально; артефакт общий).
- Автоматическая правка `~/.bashrc`/`~/.zshrc` (только печать строки).
