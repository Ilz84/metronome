# metronome

**Фреймворк дисциплины для параллельной работы ИИ-агентов** над одним
git-репозиторием: один владелец, N устройств, M агентов.

**Русский** · [English](README.en.md)

metronome ставится в любой git-проект **одной командой**. Он даёт агентам общий
источник правил (`AGENTS.md`), способ резать работу на задачи без конфликтов,
независимый ритуал приёмки и координацию между устройствами. Ниже — короткие
разделы; разверни тот, что нужен сейчас.

<details>
<summary><b>1. Зачем это и для кого</b></summary>

**Зачем.** Чтобы несколько ИИ-сессий (и ты) работали над одним репозиторием
предсказуемо: одинаковые правила на всех устройствах, задачи с непересекающимися
зонами записи, приёмка другой ролью — и никакого «два агента взяли одно и то же».

**Для кого.**

- **Один человек** — владелец репозитория и единственный судья приёмки.
- **N устройств** — твои машины (десктоп, ноутбук, сервер); любое число клонов
  одного remote с общей историей.
- **M агентов** — параллельные ИИ-сессии; у каждой свой `dev-id` и роль.

**Границы.** Metronome рассчитан на **один аккаунт** VCS. Разделение прав между
людьми и несколько аккаунтов — вне охвата: для командной работы есть обычные
PR-review и защита веток на стороне хостинга.

</details>

<details>
<summary><b>2. Возможности</b></summary>

- **Один источник правил.** Управляемый блок в `AGENTS.md` — его читают разные
  агенты (Codex, Claude Code, Gemini CLI, Cursor, Aider).
- **Волны и карточки задач.** Работа режется на независимые зоны записи; карточка
  задаёт зону, врата и зависимости — параллельные задачи не конфликтуют.
- **Роли.** Оркестратор, Исполнитель, Ревьюер, Исследователь, Дизайнер; ревью
  делает **другая** роль, а не автор.
- **Вердикты.** Приёмка по вратам с привязкой к SHA проверенного коммита — «что
  проверили, то и влили».
- **Атомарное взятие задачи** (профиль `full`). Реестр на обычном `git push`
  (compare-and-swap): одну задачу берёт ровно один агент, без брокера и без `gh`.
- **Доска `metronome board`.** Обзор волны одной командой: задачи, вердикты,
  аренды; `--json` — машинный срез для скриптов.
- **Хуки-поручни.** `pre-push` защищает ветки от force-push и удаления;
  `prepare-commit-msg` ставит атрибуцию устройства в коммит.
- **Профили `lite` / `standard` / `full`.** От лёгких правил до полного реестра
  атомарного взятия задач — выбор профиля в разделе установки.
- **Без зависимостей.** Ставится и снимается одним скриптом на `git`; на Windows
  команды запускаются в шелле **Git Bash** — он сам ничего не ставит в проект.

</details>

<details>
<summary><b>3. Установка — три шага</b></summary>

Metronome **ничего не устанавливает** и не тянет зависимостей — он лишь копирует
свои файлы в проект. Ему нужен только **git**. На Windows команды запускаются в
шелле **Git Bash**: он входит в состав пакета **Git for Windows** (он же даёт
`sh`), отдельно ставить его не нужно.

**Шаг 1. Скачать kit.**

```sh
git clone --depth 1 https://github.com/Ilz84/metronome.git /tmp/metronome
```

*Необязательно:* глобальная команда ставится один раз на машину (без sudo,
user-level); дальше в проекте достаточно `metronome install`:

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/v0.2.4/bootstrap.sh | sh -s -- --global
```

**Шаг 2. Поставить в свой проект.**

```sh
cd /path/to/your/project
sh /tmp/metronome/install.sh install . profile=full lang=ru
```

`profile=` выбирает, сколько механики поставить; `lang=` — набор документов.
`.` — каталог проекта, можно указать любой другой.

**Termux (Android):** держи проект в домашнем каталоге Termux (`~`), а не на
`/sdcard`; поставь `pkg install -y git curl`. Подробно —
`kit/docs/ru/SETUP.md` §10.

| Профиль | Что включает | Доступные команды |
|---|---|---|
| `lite` | правила в `AGENTS.md`, хуки, CLI | `start`, `doctor`, `status`, `board`, `lang`, `upgrade` |
| `standard` *(по умолчанию)* | + карточки задач, вердикты, METHODOLOGY/ROLES | lite + `task new`, `verdict new`, `merge` |
| `full` | + реестр `claims` (атомарное взятие), COORDINATION, dev-ids.txt | standard + `task take`/`heartbeat`/`release`/`list` |

`full` требует Python (`python3` или `python`) для реестра. Профиль можно сменить
позже — `sh install.sh update . profile=full`; твои файлы и история остаются.
Команда `install` сама создаёт идентичность устройства и заполняет `PROJECT.md`;
`--no-init` это пропускает, `--id=`/`--email=` задают значения явно.

**Шаг 3. Закоммить и запушь.**

Установщик сам создал идентичность устройства (`config/device`), заполнил
`.metronome/PROJECT.md`, прогнал `doctor` и напечатал (или выполнил после `y` на
терминале) команды:

```sh
git add .metronome AGENTS.md
git commit -m "chore: install metronome"
git push origin main
```

`config/device` и `state/` уже в `.metronome/.gitignore` — не коммитятся.
На других устройствах после пуша: `git pull && .metronome/metronome init` —
`init` создаст локальную идентичность и доведёт до `READY`.

Готово. Дальше сессия начинается с `.metronome/metronome start`.

> Установщик трогает в проекте ровно две вещи: каталог `.metronome/` и управляемый
> блок в `AGENTS.md`. Хуки включаются только если `core.hooksPath` свободен —
> иначе установщик предупредит и не тронет существующие хуки.

</details>

<details>
<summary><b>4. Простой пример: одна правка от задачи до влития</b></summary>

Сценарий: одна правка в `src/`, профиль `full` (реестр), один агент `pc-01`.
Показаны команды и ключевой вывод.

```sh
# Старт сессии: состояние и подсказка следующего шага
.metronome/metronome start                       # READY + next: ...

# 1. Оркестратор заводит карточку задачи и кладёт её в main
.metronome/metronome task new t1 --wave w1 --zone src/
git add agents/ && git commit -m "card(t1)" && git push origin main

# 2. Исполнитель атомарно берёт задачу (одну задачу берёт ровно один)
.metronome/metronome task take t1
#   CLAIMED t1 by pc-01
#   next: git checkout -B agent/pc-01/t1 origin/main
git checkout -B agent/pc-01/t1 origin/main

# 3. Работает в своей зоне и держит чекпоинт
#   ...правит src/...
git add -A && git commit -m "feat(t1): ..." && git push -u origin agent/pc-01/t1
.metronome/metronome task heartbeat t1 --progress "врата зелёные"

# 4. Другая роль пишет вердикт (не автор)
.metronome/metronome verdict new t1 --role Reviewer   # agents/<wave>/verdicts/<task-id>.md
#   впиши таблицу врат и строку решения: **APPROVE**; закоммить в ветку задачи

# 5. Влитие и завершение
.metronome/metronome merge t1 --branch agent/pc-01/t1
#   MERGED t1 -> main (squash @...)
.metronome/metronome task release t1
git push origin --delete agent/pc-01/t1 && git branch -D agent/pc-01/t1

# В любой момент — обзор волны
.metronome/metronome board
```

> Пример — для профиля `full` (с реестром). В `standard` реестра нет: вместо
> `task take`/`heartbeat`/`release` координация — карточки и непересекающиеся
> зоны записи. В `lite` нет и карточек — только правила, хуки и обзор волны.

</details>

<details>
<summary><b>5. Команды (шпаргалка)</b></summary>

Установщик:

```sh
sh install.sh install   [target] [profile=lite|standard|full] [lang=en|ru] [--commit|--push] [--no-init] [--dry-run]
sh install.sh update    [target] [profile=...] [lang=...] [--dry-run]
sh install.sh status    [target]
sh install.sh uninstall [target]
```

CLI — `.metronome/metronome`:

| Команда | Что делает |
|---|---|
| `start` | вход в сессию: состояние и следующий шаг |
| `doctor` | диагностика готовности (врата) |
| `init` | настроить устройство: `config/device`, `PROJECT.md`, `doctor` |
| `status` | снимок установки (без сети) |
| `board [--json]` | обзор волны: задачи, вердикты, аренды |
| `task new <id> --wave <w> --zone <paths>` | карточка задачи (`standard`+) |
| `task take <id>` | атомарно взять задачу (`full`) |
| `task heartbeat <id>` | продлить аренду и чекпоинт (`full`) |
| `task release <id>` | освободить задачу (`full`) |
| `task list` | активные аренды (`full`) |
| `verdict new <id>` | карточка вердикта (`standard`+) |
| `merge <id>` | сериализованный squash-merge (`standard`+) |
| `lang [<l>]` | показать или сменить язык документов |
| `upgrade [<kit-dir>]` | обновить установку из kit |

Каждая команда печатает финальной строкой `next:` — готовое следующее действие.

</details>

<details>
<summary><b>6. Обновление и снятие</b></summary>

```sh
sh /tmp/metronome/install.sh update .      # обновить ядро (твои файлы не трогает)
sh /tmp/metronome/install.sh uninstall .   # снять kit
metronome uninstall                        # то же с глобальной командой
metronome selfuninstall                    # снять саму глобальную команду
```

`update` перезаписывает только ядро; `PROJECT.md`, `config/` и `state/` остаются
нетронутыми. `uninstall` возвращает то, что делал сам установщик (блок в
`AGENTS.md`, каталог, `core.hooksPath`), и печатает проверку остатков. История и
ветка `claims` на remote не переписываются — об этом он тоже сообщает.
`metronome uninstall` работает из любого места проекта и идемпотентен
(повторный запуск — `already uninstalled`, код 0), `agents/` и твои файлы
сохраняются. `metronome selfuninstall` удаляет только диспетчер и кэш — проекты
самодостаточны; офлайн-эквивалент — `sh install.sh --global --uninstall`.

</details>

<details>
<summary><b>7. Честно: механизм и дисциплина</b></summary>

Metronome делает правильное поведение удобным, а отклонение — заметным, но почти
не принуждает. Модель угроз — **доверенные дисциплинированные агенты одного
владельца**; защищаемся от забывчивости и гонок, а не от злонамеренности.

- Единственная распределённая **механическая** гарантия — атомарное взятие задачи
  (`git push` compare-and-swap в ветке `claims`, профиль `full`).
- Хуки (`pre-push`, `prepare-commit-msg`) — **поручни** на устройстве: обходятся
  `--no-verify`. Жёсткая защита веток — на стороне хостинга.
- Вердикт — **рекомендательный**; «основная ветка всегда зелёная» — **мягкий**
  инвариант: держится ритуалом merge и, по желанию, правилами репозитория.

Подробнее — в `DESIGN.md`.

</details>

---

Лицензия: MIT — см. `LICENSE`.
