# GUIDE.md — установка, удаление и правильная работа

Это пошаговое руководство для человека, который впервые видит metronome. Оно
покрывает Linux, Windows 11 и Termux (Android): как поставить инструмент
глобально, как поставить metronome в проект, как удалить и как работать с ним без
типичных ошибок.

Внутри установленного проекта команда доступна как `.metronome/metronome ...`;
если поставлен глобальный инструмент, в проекте работает короткая форма
`metronome ...`. В примерах ниже используется `metronome`; без глобального
инструмента заменяйте его на `.metronome/metronome` внутри проекта или
запускайте `sh ~/metronome-kit/install.sh ...` для установки и удаления.

## Установка

Metronome не тянет сервисов и не ставит зависимостей в проект: нужен только `git`
(а для `full` ещё Python) и один remote-репозиторий, куда у тебя есть доступ на
push. Один проект — один владелец; несколько аккаунтов не поддерживаются.

Примеры с `curl` ниже используют переходящий тег `latest`: он всегда указывает
на коммит последнего релиза.

### Linux

**Глобальный инструмент.** Поставь `git` и `curl` штатным пакетным менеджером
(ниже пример для Debian/Ubuntu), затем выполни:

```sh
sudo apt install -y git curl
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
export PATH="$HOME/.local/bin:$PATH"
metronome version
```

Строка `PATH` нужна, чтобы оболочка нашла команду; если у тебя не bash, добавь её
в профиль своей оболочки. Проверка: `metronome version` печатает версию
инструмента.

**Проект.** Перейди в корень git-репозитория (не в подкаталог) и поставь
metronome:

```sh
cd ~/projects/my-app
metronome install . profile=full
```

`profile=full` включает реестр задач и требует Python (`python3` или `python`).
Если Python нет или реестр не нужен, используй `profile=standard` (по умолчанию)
или `profile=lite`. Русский набор документов: добавь `lang=ru` (по умолчанию
`lang=en`).

### Windows 11

**Подготовка.** Установи Git for Windows и открой **Git Bash** (не PowerShell и не
cmd): в нём есть `git`, `sh` и `curl`. Все команды ниже выполняй в Git Bash.

**Глобальный инструмент.** Выполни:

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
export PATH="$HOME/.local/bin:$PATH"
metronome version
```

**Проект.** Перейди в корень git-репозитория и поставь metronome:

```sh
cd ~/projects/my-app
metronome install . profile=full
```

В Git Bash путь `~/projects/my-app` соответствует твоему домашнему каталогу
(например `/c/Users/you/projects/my-app`); можно перейти и по явному пути
`cd /c/Users/you/projects/my-app`. Не запускай установщик из PowerShell/CMD. Для
`full` нужен Python 3 в `PATH`; если его нет, выбери `profile=standard` или
установи Python и перезапусти Git Bash.

### Termux (Android)

**Подготовка.** Держи проект в домашнем каталоге Termux (`~`), а не на `/sdcard`:
на общем хранилище не сохраняются exec-биты, а они нужны git-хукам. Поставь
пакеты и задай git-идентичность:

```sh
pkg update && pkg install -y git curl
pkg install -y python
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

Строка `pkg install -y python` нужна только для `profile=full`; для `standard` и
`lite` её можно пропустить.

**Глобальный инструмент.** Выполни:

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
export PATH="$HOME/.local/bin:$PATH"
metronome version
```

**Проект.** Перейди в проект в `~` и поставь metronome:

```sh
cd ~/my-app
metronome install . profile=full
```

Не используй `/sdcard` и общие папки: проект и его `.git` должны лежать в `~`.

### После установки в проект

Установщик создаёт локальную идентичность устройства
(`.metronome/config/device`), заполняет `.metronome/PROJECT.md`, включает хуки,
если `core.hooksPath` свободен, и запускает `.metronome/metronome doctor`. Дождись
`result: READY`; если написано `NOT_READY`, выполни `.metronome/metronome init` и
исправь подсказки. Затем закоммить артефакт проекта и запушь:

```sh
git add .metronome AGENTS.md
git commit -m "chore: install metronome"
git push origin main
```

`config/device` и `.metronome/state/` — локальные: они перечислены в
`.metronome/.gitignore` и не коммитятся. На втором устройстве после пуша выполни
`git pull && .metronome/metronome init`.

**Без глобального инструмента.** Если не хочешь ставить `metronome` в систему,
поставь проект напрямую из kit-чекаута (работает офлайн):

```sh
git clone --depth 1 https://github.com/Ilz84/metronome.git ~/metronome-kit
sh ~/metronome-kit/install.sh install . profile=full
```

Онлайновый вариант без kit-чекаута — выполнить из корня проекта:
`curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- profile=full`
(добавь `lang=ru` при необходимости).

## Удаление

Удаление двух независимых уровней: артефакта проекта и глобального инструмента.
Оба идемпотентны: повторный запуск печатает `already uninstalled` и завершается с
кодом `0`.

### Удалить из проекта

С глобальным инструментом — из любого места внутри проекта:

```sh
metronome uninstall --yes
```

Без `--yes` на терминале будет один вопрос `y/N`; в скриптах и CI вопрос не
задаётся. Цель можно указать явно:
`metronome uninstall /path/to/project --yes` (это должен быть корень
репозитория, не подкаталог).

Без глобального инструмента — из kit-чекаута:

```sh
sh ~/metronome-kit/install.sh uninstall . --yes
```

Что удаляется: `.metronome/core/`, `.metronome/docs/`, `.metronome/metronome`,
`.metronome/manifest.txt`, управляемый блок в `AGENTS.md` и возврат
`core.hooksPath` (если он был наш). Что остаётся: `.metronome/PROJECT.md`,
`.metronome/config/`, `.metronome/state/`, каталог `agents/`, твои файлы, история
git и ветка `claims` на remote. Установщик печатает `removed:` и `kept:` и
проверку остатков.

На Linux, Windows 11 (Git Bash) и Termux команды одинаковые; в Termux запускай из
`~`, а не с `/sdcard`.

### Удалить глобальный инструмент

Удаляет только сам инструмент (диспетчер `~/.local/bin/metronome` и кэш
`~/.local/share/metronome`); проектные установки остаются самодостаточными.

```sh
metronome selfuninstall --yes
```

Офлайн-эквивалент без установленного диспетчера — из kit-чекаута:

```sh
sh ~/metronome-kit/install.sh --global --uninstall --yes
```

На терминале без `--yes` будет вопрос `y/N`. Опасные значения `METRONOME_SHARE` и
`METRONOME_BIN` (пустой путь, относительный путь, `..`, `/`, корень диска или
`$HOME`) отвергаются до удаления с кодом `1` и строкой `next:`. После снятия
убери строку `~/.local/bin` из профиля оболочки (`~/.bashrc`), если добавлял её
сам; каталог `~/.local/bin` может использоваться другими программами, поэтому
удаляй только свою строку. На Windows 11 это `~/.bashrc` в Git Bash; на Termux —
`~/.bashrc`; на Linux — профиль твоей оболочки.

## Как правильно работать

Metronome — это метроном, а не автор музыки: он держит такт, но партию играешь ты
и твои агенты. Правильная работа — это маленькие задачи в отдельных ветках, один
писатель на зону, проверка другой ролью и влитие только после вердикта.

### Профили

| Профиль | Что ставит | Для кого |
|---|---|---|
| `lite` | правила `AGENTS.md`, хуки, CLI | один агент или простой проект |
| `standard` | + карточки задач, вердикты, METHODOLOGY/ROLES | параллельные агенты без реестра |
| `full` | + реестр `claims` и `COORDINATION`, нужен Python | несколько устройств и агентов, атомарное взятие |

Если сомневаешься, начинай со `standard`; `full` включай, когда реально работают
несколько агентов или устройств одновременно. Профиль меняется позже:
`sh ~/metronome-kit/install.sh update . profile=full`; пользовательские файлы и
история сохраняются.

### Один такт работы

Один такт — одна задача от карточки до влития. Пример для `full` (в `standard`
шаги `task take`, `heartbeat` и `release` заменяются дисциплиной карточек и зон,
в `lite` нет карточек и вердиктов):

```sh
# Session start and readiness
metronome start
metronome doctor

# 1. Orchestrator creates a card in main
metronome task new t1 --wave w1 --zone src/
git add agents/ && git commit -m "card(t1)" && git push origin main

# 2. Implementer takes the task atomically (full)
metronome task take t1
git checkout -B agent/pc-01/t1 origin/main

# 3. Work only in the card zone, run gates, push the branch
git add -A && git commit -m "feat(t1): ..." && git push -u origin agent/pc-01/t1
metronome task heartbeat t1 --progress "gates green"

# 4. Another role writes the verdict (not the author)
metronome verdict new t1 --role Reviewer
# edit agents/<wave>/verdicts/<task-id>.md: gates + **APPROVE**, then commit

# 5. Merge after APPROVE, release the claim, delete the branch
metronome merge t1 --branch agent/pc-01/t1
metronome task release t1
git push origin --delete agent/pc-01/t1
git branch -D agent/pc-01/t1

# 6. Overview at any moment
metronome board
```

Каждая команда печатает последней строкой `next:` — это готовое следующее
действие; следуй ему. `metronome task take` печатает `CLAIMED`, `HELD_BY_OTHER`
(задача занята — не бери, выбери другую) или `CONTENDED` (гонка — повтори позже);
в `full` heartbeat и пуш ветки обязательны, иначе аренда истечёт.

Вердикт пишет другая роль, а не автор; в вердикте должны быть SHA проверенного
коммита, команды врат и решение `**APPROVE**` или `**REJECT**`. `metronome merge`
вливает только после APPROVE и останавливается, если после проверенного SHA
кто-то тронул код.

### Несколько устройств

Первый клон делает установку и коммитит `.metronome/` и `AGENTS.md`. Остальные
устройства после `git pull` выполняют `.metronome/metronome init`: создаётся
локальный `id` (не копируй `config/device` с другого устройства!), заполняется
`PROJECT.md`, проверяется `doctor`.

В `full` ветка `claims` на remote — единственный источник правды о том, кто взял
задачу; не удаляй и не переписывай её вручную. Просроченную аренду можно
перехватить через `metronome task take`, сохранив чекпоинт; подробности — в
`COORDINATION.md`.

Работай в отдельных ветках `agent/<dev-id>/<task-id>-<topic>` и не трогай чужие
ветки; после `release` удали ветку задачи.

### Обновление

Обновить ядро в проекте (пользовательские файлы `PROJECT.md`, `config/`, `state/`
сохраняются):

```sh
sh ~/metronome-kit/install.sh update .
metronome selfupdate
```

`sh ~/metronome-kit/install.sh update .` обновляет проект из kit-чекаута;
`metronome selfupdate` обновляет глобальный инструмент до последнего тега;
`metronome selfupdate --check` только показывает доступный тег. После обновления
проверь `.metronome/metronome doctor`.

## Если что-то пошло не так

- `NOT_READY` или `[!]` в `doctor`: выполни `metronome doctor` и иди по строкам
  `next:`; чаще всего мешает занятый `core.hooksPath` (husky/lefthook/pre-commit)
  или отсутствующий Python для `full`.
- `HELD_BY_OTHER` (код `2`): задача занята другим агентом — выбери другую, не
  перехватывай силой. `CONTENDED` (код `3`): гонка при push — повтори позже.
- Windows 11: команды выполняй в Git Bash; если `python` не найден для `full`,
  установи Python 3 или выбери `profile=standard`; при необходимости закрепи
  интерпретатор через `METRONOME_PYTHON`.
- Termux: проект должен быть в `~`, не на `/sdcard`; поставь
  `pkg install -y git curl`, а для `full` — `pkg install -y python`.
- Удаление: если установщик написал `kept:` или `residual:`, он честно перечислил
  сохранённые пользовательские файлы и следы; удаляй их вручную только если они
  действительно не нужны. Историю git и ветку `claims` metronome не переписывает.
- Не удаляй каталог `.metronome/` через `rm -rf`: используй `metronome uninstall`
  или `metronome selfuninstall` — они сохраняют твои файлы и отказываются трогать
  опасные пути.
