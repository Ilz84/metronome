# SETUP.md - настройка устройства и проекта

Делается **один раз на устройство**. Нужен только git (на Windows — **Git Bash**
из комплекта git).

## 1. Быстрый старт

Поставь kit в проект одной командой:

```sh
git clone --depth 1 https://github.com/Ilz84/metronome.git /tmp/metronome
```

```sh
cd /path/to/your/project
sh /tmp/metronome/install.sh install .
```

Команда `install` копирует kit, затем настраивает это устройство: генерирует
читаемый `id` (например `brisk-otter-42`), берёт `email=` из git, заполняет
`.metronome/PROJECT.md` найденными командами и вратами, включает хуки, если
`core.hooksPath` свободен, и завершается `.metronome/metronome doctor` ->
`result: READY`. Затем печатает команды коммита/пуша (или спрашивает на
терминале). `profile=` и `lang=` выбирают профиль (`lite`, `standard`, `full`)
и набор документов; по умолчанию — `standard` / `en`.

## 2. Другое устройство (`init`)

Артефакт проекта (`.metronome/` и `AGENTS.md`) коммитится один раз и общий;
идентичность устройства локальна и в gitignore. На втором устройстве после
первого пуша:

```sh
git pull
.metronome/metronome init
```

`init` идемпотентен: он не перетирает существующий `id` и заполненный
`.metronome/PROJECT.md`. Полезные флаги: `--id`, `--email`, `--project`
(перезаполнить из отредактированного шаблона, сохранив `PROJECT.md.bak`),
`--no-fill`, `--force` (сменить id). Порядок email: `email=` в
`.metronome/config/device`, затем `git config --get user.email`, затем
`git config --global --get user.email`, затем запрос, затем пусто (email
необязателен и не блокирует `doctor`).

## 3. Идентичность устройства

Идентичность устройства канонична в `.metronome/config/device` (`id=`,
`email=`); git-конфиг `metronome.*` — только переходный фолбэк. Хук
`.metronome/core/hooks/prepare-commit-msg` читает `email=` из этого файла; если
файла или поля нет, он берёт `git config metronome.email`, затем
`git config metronome.noreply` (канонический `ID+login` получает
`@users.noreply.github.com`); если ничего нет, трейлер не добавляется.

При `profile=full` команда `init` добавляет сгенерированный id в
`.metronome/config/dev-ids.txt` — общий реестр всех dev-id (не используй чужой
id: общий id ломает координацию совместного владения на remote).

## 4. Хуки

Хук `.metronome/core/hooks/pre-push` защищает историю защищённых веток. Если
`core.hooksPath` был свободен, `install`/`init` уже включили его. Иначе выполни:

```sh
git config core.hooksPath .metronome/core/hooks
```

**Проверка:** `sh .metronome/core/hooks/pre-push </dev/null` не должен падать;
настоящий триггер — форсированный `git push` в защищённую ветку.

> **Важно.** `core.hooksPath` **не** сливается с `.git/hooks` или сторонними
> менеджерами хуков (husky/lefthook/pre-commit). Если они уже используются,
> установщик предупреждает и **не** включает хуки; тогда либо оставь защиту
> правилом, либо подключи цепочку хуков вручную. `.metronome/metronome doctor`
> сообщает об этом.

Также перечисли защищённые ветки в `.metronome/config/protected` (по одной в
строке; хук читает этот файл, переходный фолбэк — `git config metronome.protected`):

```
master main claims
```

## 5. Совместимость с агентскими инструментами

Корень — `AGENTS.md` (стандарт, который читают Codex, Claude Code, Gemini CLI,
Aider, Cursor). Если твой инструмент ищет другое имя, сделай тонкий шим:

```sh
ln -s AGENTS.md CLAUDE.md        # Claude Code/Anthropic
# .cursorrules / GEMINI.md - likewise, with one line "see AGENTS.md"
```

Не дублируй правила в шимах — только ссылка на AGENTS.md.

## 6. Атрибуция (много устройств — один аккаунт)

- Трейлер `Co-Authored-By: Agent <…>` добавляет хук
  `.metronome/core/hooks/prepare-commit-msg`, используя порядок email выше.
- Чтобы свести разные email устройств к одной канонической идентичности,
  используй `.mailmap` (см. `git help mailmap`).

## 7. Сериализация merge

Только профиль `full`: очереди merge у личного репозитория нет; сериализация
получается из непересекающихся зон записи и атомарного claim by construction,
ритуала merge и опциональных серверных правил — см.
`.metronome/docs/<lang>/COORDINATION.md` §8. В `standard` сериализация — это
карточки и непересекающиеся зоны записи; реестра нет. Реестру `full` нужен
интерпретатор Python: CLI пробует `python3`, затем `python`, а вызывающий может
закрепить свой через `METRONOME_PYTHON` (например, venv) — удобно на хостах без
глобального `python3` (Windows/Git Bash).

## 8. Проверка, PROJECT.md, снятие

Проверить готовность можно в любой момент:

```sh
.metronome/metronome doctor
```

Ожидаемо: `result: READY` и все проверки `[ok]`; до настройки команда печатает
`NOT_READY` и команды исправлений. `PROJECT.md` заполняется командой `init`;
проверь блок `Auto-filled by metronome init` и уточни назначение, врата и
горячие файлы — ядро ссылается на этот файл.

Снятие — `metronome uninstall [target] [--yes]` с глобальным инструментом (или
`sh install.sh uninstall [target] [--yes]` из чек-аута kit). На терминале он
спрашивает подтверждение, `--yes`/`-y` пропускает вопрос, а неинтерактивный
запуск (скрипты/CI) идёт без вопроса. M-зона metronome удаляется,
пользовательские файлы (`PROJECT.md`, `config/`, `state/`) и `agents/`
сохраняются; повторный запуск сообщает `already uninstalled` и завершается с
кодом 0.

## 9. Глобальная команда (опционально)

Поставь инструмент один раз на машину (user-level, без sudo), затем используй
`metronome` из любого каталога. Сетевой вход — `bootstrap.sh` из переходящего
тега `latest` (всегда последний релиз):

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
```

В проекте `metronome install` выполняет тот же поток, что `install.sh install .`;
внутри установленного проекта `metronome` передаёт команды в `.metronome/metronome`;
`metronome selfupdate` обновляет кэш инструмента; `metronome version` показывает
версии инструмента и проекта (и дрейф). `metronome selfuninstall` снимает сам
инструмент (диспетчер и кэш; проектные установки самодостаточны),
`sh install.sh --global --uninstall` — офлайн-эквивалент. Убери строку
`~/.local/bin` из профиля оболочки, если добавлял её. Переопределения:
`METRONOME_SHARE`, `METRONOME_BIN`, `METRONOME_URL`.

## 10. Termux (Android)

Держи проект в домашнем каталоге Termux (`~`), а не на общем хранилище: на
`/sdcard` не сохраняются надёжно exec-биты, а они нужны git-хукам. Поставь
зависимости и задай git-идентичность:

```sh
pkg update && pkg install -y git curl
# only for profile=full (the claim registry):
pkg install -y python
git config --global user.name  "Your Name"
git config --global user.email "you@example.com"
```

Внутри проекта ставь из чек-аута kit (работает офлайн; тот же `install.sh`,
что и на других платформах):

```sh
git clone --depth 1 https://github.com/Ilz84/metronome.git ~/metronome-kit
sh ~/metronome-kit/install.sh install "$(git rev-parse --show-toplevel)"
```

Короткий однострочник из переходящего тега `latest` — более короткий путь:

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh
```

На втором устройстве: `git pull && sh .metronome/metronome init`. Опциональный
глобальный инструмент тоже работает: `bootstrap.sh --global`, затем добавь
`~/.local/bin` в `PATH` (например, `export PATH="$HOME/.local/bin:$PATH"` в
`.bashrc`).
