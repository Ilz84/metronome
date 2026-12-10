# SETUP.md — настройка устройства и проекта

Делается **один раз на устройстве**. Требуется только git (на Windows — входящий в
git **Git Bash**).

## 1. Устройство

Почта для атрибуции коммитов — в локальном git-config (установщик её не пишет):

```sh
git config metronome.email   <you@example.com>   # реальный адрес
git config metronome.noreply <ID+login>          # канонический GitHub-noreply
```

Хук `.metronome/core/hooks/prepare-commit-msg` берёт `metronome.email`; если он не
задан — `metronome.noreply` (к нему дописывается `@users.noreply.github.com`); если
не задан ни один — трейлер не ставится.

Заведи свой id в `.metronome/config/dev-ids.txt` (не переиспользуй чужой — иначе
удалённая координация «со-владения» сломается).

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
> цепочку хуков вручную. `install.sh status` всегда об этом сообщает.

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
# .cursorrules / GEMINI.md — по аналогии, с одной строкой «см. AGENTS.md»
```

Не дублируй правила в шимах — только ссылка на AGENTS.md.

## 4. Атрибуция (несколько устройств — один аккаунт)

- Трейлер `Co-Authored-By: Agent <…>` ставит хук `.metronome/core/hooks/prepare-commit-msg`:
  берётся `git config metronome.email`, иначе `git config metronome.noreply`
  (канонический GitHub-noreply `ID+login`); если не задано ни одного — трейлер не ставится.
- Чтобы свести разные email устройств к одной канонической личности, заведи
  `.mailmap` (см. `git help mailmap`).

## 5. Merge-сериализация

Публичный репозиторий → включи нативный **merge queue** GitHub (держится зелёным
без самодельных ботов). Приватный без платного плана → дисциплина «merge после
зелёного CI».

## 6. Проверка установки

```sh
sh install.sh status
```

Ожидаемо: `установлен: да`, `блок в AGENTS.md: есть`, `core.hooksPath: … (наш)`.

## 7. Заполни PROJECT.md

Впиши команды среды, врата, основную/защищённые ветки, горячие файлы, путь бэклога —
ядро ссылается на этот файл.
