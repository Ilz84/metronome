# SETUP.md — настройка устройства и проекта

Делается **один раз на устройстве**. Требуется только git (на Windows — входящий в
git **Git Bash**).

## 1. Устройство

Канон идентичности устройства — `.metronome/config/device` (`id=`, `email=`); git
config `metronome.*` — только переходный фолбэк. Создай файл устройства из
образца (установщик его не сеет):

```sh
cp .metronome/core/templates/device.sample .metronome/config/device
```

Заполни `id=` (свой dev-id) и `email=` (атрибуция коммитов). Хук
`.metronome/core/hooks/prepare-commit-msg` читает `email=` из этого файла; если
файла или поля нет — фолбэк на `git config metronome.email`, затем
`git config metronome.noreply` (к каноническому `ID+login` дописывается
`@users.noreply.github.com`); если не задано ничего — трейлер не ставится.

Заведи свой id и в `.metronome/config/dev-ids.txt` — этот файл ставится только с
`profile=full` и является общим реестром всех dev-id, а не идентичностью текущего
устройства (не переиспользуй чужой id: общий id ломает удалённую координацию
«со-владения»).

## 2. Хуки

Хук `.metronome/core/hooks/pre-push` защищает историю защищённых веток. Если установщик
сообщил, что `core.hooksPath` свободен, он уже включил хуки. Иначе — так:

```sh
git config core.hooksPath .metronome/core/hooks
```

**Проверка:** `sh .metronome/core/hooks/pre-push </dev/null` не должен падать; реальное
срабатывание — `git push` в защищённую ветку с force.

> **Важно.** `core.hooksPath` **не объединяется** с `.git/hooks` и с чужими
> менеджерами хуков (husky/lefthook/pre-commit). Если они уже используются — установщик
> предупредит и **не** включит хуки; тогда либо оставь защиту правилом, либо настрой
> цепочку хуков вручную. `.metronome/metronome doctor` об этом сообщает.

Плюс перечисли защищённые ветки в `.metronome/config/protected` (по одной на строку;
хук читает этот файл, переходный фолбэк — `git config metronome.protected`):

```
master main claims
```

## 3. Совместимость инструментов агентов

Корень — `AGENTS.md` (стандарт; его читают Codex, Claude Code, Gemini CLI, Aider,
Cursor). Если твой инструмент ищет другое имя — сделай тонкий шим:

```sh
ln -s AGENTS.md CLAUDE.md        # Claude Code/Anthropic
# .cursorrules / GEMINI.md - likewise, with one line "see AGENTS.md"
```

Не дублируй правила в шимах — только ссылка на AGENTS.md.

## 4. Атрибуция (несколько устройств — один аккаунт)

- Трейлер `Co-Authored-By: Agent <…>` ставит хук `.metronome/core/hooks/prepare-commit-msg`:
  берётся `email=` из `.metronome/config/device`, иначе `git config metronome.email`,
  затем `git config metronome.noreply` (канонический GitHub-noreply `ID+login`); если
  не задано ничего — трейлер не ставится.
- Чтобы свести разные email устройств к одной канонической личности, заведи
  `.mailmap` (см. `git help mailmap`).

## 5. Merge-сериализация

Только `full`: merge queue личному репозиторию недоступна; сериализация — из
непересекающихся зон записи и атомарного взятия по построению, merge-ритуала и
опциональных серверных правил — см. `.metronome/docs/<lang>/COORDINATION.md` §8.
В `standard` сериализация — это карточки и непересекающиеся зоны записи; реестра нет.
Реестру профиля `full` нужен интерпретатор Python: CLI пробует `python3`, затем
`python`, а вызывающий может закрепить свой, экспортировав `METRONOME_PYTHON`
(например, venv) — удобно на хостах без глобального `python3` (Windows/Git Bash).

## 6. Проверка установки

```sh
.metronome/metronome doctor
```

Ожидаемо: `result: READY` и все проверки `[ok]`; до настройки команда печатает
`NOT_READY` и команды исправления.

## 7. Заполни PROJECT.md

Впиши команды среды, врата, основную/защищённые ветки, горячие файлы, путь бэклога —
ядро ссылается на этот файл.

## 8. Удаление

Удаление — `sh install.sh uninstall [target]`; в терминале команда запрашивает
подтверждение, `--yes`/`-y` пропускает запрос, а неинтерактивное использование
(скрипты/CI) выполняется без запроса. Зона, принадлежащая metronome, удаляется, а
пользовательские файлы (`PROJECT.md`, `config/`, `state/`) сохраняются.
