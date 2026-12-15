# DIAGRAMS.md — карты и потоки metronome

Это мысленные модели, а не второй источник правды: правила живут в `CORE.md`,
специфика проекта — в `PROJECT.md`, а точное поведение — в коде. Подписи на
схемах остаются на английском в обоих языках; проза вокруг переведена. Начни с
общей карты системы, затем переходи к нужному уровню или ситуации.

## 1. Общая карта: кто с кем говорит

```mermaid
flowchart TB
    subgraph Source["Source kit (release tag latest)"]
        KIT["install.sh + kit/"]
    end

    subgraph Tool["Optional: global tool (per machine)"]
        DISP["dispatcher: ~/.local/bin/metronome"]
        CACHE["cache: ~/.local/share/metronome/kit/version"]
    end

    subgraph Repo["Your git repository"]
        AGENTS["AGENTS.md (managed block)"]
        META[".metronome/ (project artifact)"]
        CLI[".metronome/metronome (project CLI)"]
        HOOKS["core/hooks/ (pre-push, prepare-commit-msg)"]
        STATE["state/ (local cache and log)"]
        AG["agents/ (cards and verdicts)"]
    end

    subgraph Remote["Git remote"]
        MAIN["main branch"]
        CLAIMS["claims branch (full registry)"]
    end

    AGENT["AI agents / owner"]
    DASH["dashboard.py (full)"]

    KIT -->|install.sh install| META
    KIT -->|install.sh --global| DISP
    DISP --> CACHE
    CACHE -->|forward inside a project| CLI
    DISP -->|forward| CLI
    CLI --> STATE
    CLI -->|read/write cards and verdicts| AG
    CLI -->|claim CAS push| CLAIMS
    CLI -->|squash merge| MAIN
    AG --> MAIN
    HOOKS -->|guard and attribution| AGENT
    AGENT -->|rules and next| AGENTS
    AGENT -->|commands| CLI
    AG --> DASH
    CLI -->|board --json| DASH
```

CLI проекта — центр поведения на уровне проекта: он работает с локальным
состоянием, карточками и вердиктами и двумя удалёнными ветками. Хуки — это
локальные поручни устройства, а не сервер. Глобальный инструмент — лишь диспетчер
и кэш kit'а; артефакт проекта самодостаточен без него.

## 2. Три уровня: kit, глобальный инструмент, проект

```mermaid
flowchart LR
    KIT["Kit source<br/>release tag (latest -> vX.Y.Z)"]
    BOOT["bootstrap.sh<br/>curl one-liner"]
    INST["install.sh"]
    subgraph Global["1. Global tool (optional, per machine)"]
        D["dispatcher<br/>~/.local/bin/metronome"]
        C["cache<br/>~/.local/share/metronome/kit/version"]
    end
    subgraph Project["2. Project artifact (self-contained, in git)"]
        P[".metronome/ + AGENTS.md block"]
        DEV["config/device + PROJECT.md (local setup)"]
    end

    KIT --> BOOT --> INST
    INST -->|--global| D
    INST -->|--global| C
    INST -->|install .| P
    P --> DEV
    D -->|inside a project| P
    P -.->|uninstall leaves tool| D
    D -.->|selfuninstall leaves project| P
```

| Действие | Глобальный инструмент (на машину) | Артефакт проекта (в git) | Пользовательские данные и протокол |
|---|---|---|---|
| `install` / `update` | `selfupdate` подменяет кэш | заменяет только M-зону | U/S и `agents/` остаются |
| `uninstall` | не трогается | удаляет M-зону, блок и свой hooksPath | U/S, `agents/`, история и `claims` остаются |
| `selfuninstall` | удаляет диспетчер и кэш | не трогается | остаются |

URL в инструкциях использует переходящий тег `latest`. В `bootstrap.sh`
релизного коммита `DEFAULT_REF` закреплён на тот же релиз и сверяет `VERSION`
клона, поэтому установленный продукт всё равно берётся из одного точного
релизного тега.

## 3. Карта владения: что трогают update и uninstall

```text
project-root/
├── AGENTS.md                 managed block (installed/removed by installer)
├── agents/                   cards, verdicts, history (survives uninstall)
└── .metronome/
    ├── metronome             M  project CLI
    ├── manifest.txt          M  install metadata (version/profile/lang/layout)
    ├── .gitattributes        M
    ├── .gitignore            M
    ├── core/                 M  CORE, hooks, templates, tools
    ├── docs/<lang>/          M  localized docs (exactly one language)
    ├── PROJECT.md            U  project-specific truth (edit freely)
    ├── config/               U  device id, protected branches, dev-ids
    └── state/                S  local state.json, claims cache, tmp
```

| Зона | Что здесь | При `update` | При `uninstall` |
|---|---|---|---|
| M (metronome-owned) | CLI, `manifest.txt`, `.gitattributes`, `.gitignore`, `core/`, `docs/<lang>/` | заменяется целиком | удаляется |
| U (user-owned) | `PROJECT.md`, `config/` | сохраняется | сохраняется |
| S (state) | `state/` | сохраняется | сохраняется |
| Вне каталога | блок `AGENTS.md`, `core.hooksPath`, `agents/` | сохраняется (блок обновляется) | блок снимается; hooksPath возвращается, если он наш; `agents/` остаётся |

## 4. Установка: от curl до READY

```mermaid
sequenceDiagram
    actor User
    participant Boot as bootstrap.sh (latest)
    participant Inst as install.sh
    participant Tool as global tool
    participant Repo as project repo

    User->>Boot: curl ... | sh [-s -- --global]
    Boot->>Boot: clone release tag (DEFAULT_REF = VERSION)
    alt --global
        Boot->>Inst: install.sh --global
        Inst->>Tool: cache kit/version + atomic current + dispatcher
    else project install
        Boot->>Inst: install.sh install ROOT
        Inst->>Repo: seed M-zone, U/S if absent, AGENTS.md block
        Inst->>Repo: enable hooks if core.hooksPath is free
        Inst->>Repo: init device/PROJECT.md, run doctor
    end
```

Если `core.hooksPath` уже принадлежит другому инструменту, установщик
предупреждает и не заменяет его. Проект всё равно можно установить; `doctor`
покажет готовность и точный блокер. На втором устройстве после получения
установленного артефакта запусти `init`, чтобы создать локальную идентичность
устройства и дойти до `READY`.

## 5. Один такт: задача от карточки до влития

```mermaid
flowchart TD
    A["task new: card + write zone in main"] --> B{"profile=full?"}
    B -->|yes| C["task take: CLAIMED or HELD_BY_OTHER"]
    C --> D["branch agent/DEV/TASK; work only in zone"]
    B -->|no (standard)| D
    D --> E["commit, push branch, heartbeat (full)"]
    E --> F["verdict new: another role writes gates + decision"]
    F --> G{"decision?"}
    G -->|REJECT| D
    G -->|APPROVE| H["merge: check SHA, clean diff, patches"]
    H --> I["MERGED squash to main"]
    I --> J["task release (full); delete task branch"]
    J --> K["board: overview and next:"]
```

| Этап | `lite` | `standard` | `full` |
|---|---|---|---|
| Правила, хуки, CLI | да | да | да |
| Карточки задач и вердикты | нет | да | да |
| Атомарное взятие, аренда, реестр claims | нет | нет | да |
| `task new` / `verdict new` / `merge` | нет | да | да |

В `standard` шаги взятия и освобождения заменяются дисциплиной карточек и зон.
В `lite` карточек и вердиктов нет — только правила, хуки и доска.

## 6. Реестр claims: гонка и аренда

```mermaid
sequenceDiagram
    participant A as Agent A
    participant B as Agent B
    participant R as remote claims branch
    participant L as local state/claims cache

    A->>R: claim t1 (git push CAS)
    B->>R: claim t1 (git push CAS)
    R-->>A: accepted (first push)
    R-->>B: rejected non-fast-forward
    A->>L: CLAIMED t1
    B->>L: refresh, see HELD_BY_OTHER or CONTENDED
    Note over A,R: lease has TTL; heartbeat keeps it alive
    Note over R: expired lease can be taken over with progress
```

Удалённая ветка `claims` — это реестр и единственная распределённая механическая
гарантия. Локальный кэш в `state/` лишь отражает его и сам по себе никогда не
разрешает взятие. Если исход push остаётся неопределённым после ретраев, CLI
сообщает `CONTENDED`, а не делает вид, что задача свободна.

## 7. Вердикт и merge: что проверяет merge

```mermaid
flowchart TD
    V["verdict file in agent branch"] --> D{"decision line?"}
    D -->|unfilled/pending| X["merge stops: not filled"]
    D -->|REJECT| Y["merge stops: rejected"]
    D -->|APPROVE| S{"verdict SHA is ancestor of branch HEAD?"}
    S -->|no| Z["merge aborts: verdict stale"]
    S -->|yes| C{"non-agents diff after SHA?"}
    C -->|yes| Z2["merge aborts: code changed after verdict"]
    C -->|no| P{"patch-id reviewed diff == squash diff?"}
    P -->|no| Z3["merge aborts: invariant mismatch"]
    P -->|yes| M["squash merge to main: MERGED t1"]
```

Вердикт привязывает проверенный коммит через его SHA. `merge` отказывает
устаревшему вердикту, коду, изменённому после проверенного SHA, и несовпадению
patch-id: на `main` попадает ровно то, что проверили. Повторный merge уже влитой
задачи отвечает `ALREADY_MERGED`; молча перевливать он не будет.

## 8. Поручни и стены: механизм против дисциплины

| Гарантия | Механизм или дисциплина | Где живёт | Предел или обход |
|---|---|---|---|
| Одну задачу берёт ровно один | механизм (git push CAS) | удалённая ветка `claims` (`full`) | нужен доступ на push и достижимый remote |
| Защищённые ветки против force-push/удаления | поручень устройства | хук `pre-push` | `--no-verify`; устройство без kit'а |
| Атрибуция коммита по устройству | поручень устройства | хук `prepare-commit-msg` + email | нет email или конфига хука |
| Приёмка другой ролью | дисциплина (advisory) | процесс + файл вердикта | самоприёмка технически неотличима |
| Основная ветка зелёная | мягкая дисциплина | ритуал merge + зелёные врата | прямой fast-forward push не блокируется |
| Один писатель на зону | дисциплина + конфликт git | зона записи в карточке | правки вне зоны не блокируются |
| Жёсткие правила ветвей и CI | сторона хостинга | защита веток и CI | настраивается вне metronome |

Модель угроз — один владелец и доверенные дисциплинированные агенты. Metronome
делает правильное поведение удобным, а отклонение заметным; он не притворяется
системой контроля доступа или песочницей.

## 9. Глобальный инструмент: диспетчер, кэш, selfupdate

```mermaid
flowchart TD
    CMD["metronome ..."] --> SAFE["guard METRONOME_SHARE / METRONOME_BIN"]
    SAFE --> CUR["read $METRONOME_SHARE/current"]
    CUR --> MISS{"cache kit/VERSION/install.sh?"}
    MISS -->|no| ERR["NOT_READY rc 4<br/>next: bootstrap or install.sh --global"]
    MISS -->|yes| PROJ{"inside a metronome project?"}
    PROJ -->|yes| CLI[".metronome/metronome ..."]
    PROJ -->|no| TOOL{"command?"}
    TOOL --> INSTALL["install / update / uninstall"]
    TOOL --> VERSION["version / --help"]
    TOOL --> SELFUP["selfupdate: sort v* tags, clone, verify VERSION, swap cache"]
    TOOL --> SELFUN["selfuninstall: remove dispatcher + cache"]
```

`selfupdate` выбирает численно последний тег `v*`, сверяет `VERSION` и заменяет
кэш kit'а; старые версии в кэше автоматически не чистятся. Опасные значения
`METRONOME_SHARE` или `METRONOME_BIN` отвергаются до любого удаления. Проекты
после установки от глобального инструмента не зависят.

## 10. Дашборд: от состояния к странице

```mermaid
flowchart LR
    subgraph Sources
        C["task cards + verdicts (agents/)"]
        S[".metronome/state/claims cache"]
    end
    CLI["metronome board --json"] --> JSON["clean JSON snapshot (rc 0)"]
    C --> CLI
    S --> CLI
    JSON --> D1["dashboard.py: --json-file, stdin, or auto CLI"]
    D1 --> O1["HTML file or stdout"]
    JSON --> D2["dashboard.py --serve [--port N]"]
    D2 --> O2["http://127.0.0.1:port/ (fresh render per GET)"]
    D2 --> E["500 with reason if source fails"]
```

Дашборд — внешний потребитель машинного контракта `board --json`: сначала
проверяет код возврата, потом разбирает JSON и экранирует каждую строку.
Рендерер поставляется в профиле `full`. `--serve` слушает только loopback; он не
заменяет CLI и не становится ещё одним источником правды.

## 11. Ситуации: что произошло и что делать

| Ситуация | Значение | Что делать |
|---|---|---|
| `READY` | врата пройдены | следовать строке `next:` |
| `NOT_READY` | какое-то врата не пройдены (install, hooks, device, project, lang) | прочитать проверки, запустить `doctor`, починить первую упавшую |
| чужой `core.hooksPath` | хуками владеет другой инструмент; установщик их не заменил | оставить тот инструмент или разобрать конфликт вручную; `doctor` это покажет |
| `HELD_BY_OTHER` | активная аренда у другого владельца | взять другую задачу или подождать; не обходить реестр силой |
| `CONTENDED` | исход push остался неопределённым после ретраев | проверить удалённую ветку `claims` и повторить позже |
| аренда истекла | другое устройство может перехватить задачу | вовремя делать `heartbeat` и пушить ветку |
| `merge` останавливается | вердикт не заполнен, код изменён после SHA или не совпал patch | перепроверить и исправить вердикт; не обходить `merge` |
| нет Python (`full`) | реестр не может работать | установить Python или задать `METRONOME_PYTHON`; либо перейти на `standard` |
| `already uninstalled` | удаление идемпотентно | ничего не делать; код возврата `0` |
| небезопасный путь `METRONOME_*` | guard отверг путь до удаления | исправить переменную окружения; не указывать `/`, `$HOME` или `..` |

Пошаговые команды — в `GUIDE.md` и `SETUP.md`; правила — в `CORE.md` и
`PROJECT.md`.
