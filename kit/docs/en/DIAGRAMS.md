# DIAGRAMS.md — maps and flows of metronome

These are mental models, not a second source of truth: the rules live in `CORE.md`,
the project specifics in `PROJECT.md`, and the exact behavior in the code. Diagram
labels stay in English in both languages; the prose around them is translated.
Start with the system map, then jump to the level or situation you need.

## 1. System map: who talks to what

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

The project CLI is the center of the project-level behavior: it works with local
state, cards and verdicts, and the two remote branches. Hooks are device-local
guardrails, not a server. The global tool is only a dispatcher plus a cached kit;
the project artifact is self-contained without it.

## 2. Three levels: kit, global tool, project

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

| Action | Global tool (per machine) | Project artifact (in git) | User/protocol data |
|---|---|---|---|
| `install` / `update` | `selfupdate` swaps the cache | replaces only the M-zone | U/S and `agents/` stay |
| `uninstall` | not touched | removes M-zone, block, own hooksPath | U/S, `agents/`, history, `claims` stay |
| `selfuninstall` | removes dispatcher and cache | not touched | stays |

The URL in the instructions uses the moving `latest` tag. The release commit's
`bootstrap.sh` pins `DEFAULT_REF` to that same release and verifies the cloned
`VERSION`, so the installed product still comes from one exact release tag.

## 3. Ownership map: what update and uninstall touch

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

| Zone | What is here | On `update` | On `uninstall` |
|---|---|---|---|
| M (metronome-owned) | CLI, `manifest.txt`, `.gitattributes`, `.gitignore`, `core/`, `docs/<lang>/` | replaced as a set | removed |
| U (user-owned) | `PROJECT.md`, `config/` | kept | kept |
| S (state) | `state/` | kept | kept |
| Outside the folder | `AGENTS.md` block, `core.hooksPath`, `agents/` | preserved (block updated) | block removed; hooksPath restored if ours; `agents/` kept |

## 4. Installation: from curl to READY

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

If `core.hooksPath` already belongs to another tool, the installer warns and does
not replace it. The project can still install; `doctor` reports readiness and the
exact blocker. On a second device, after pulling the installed artifact, run
`init` to create the local device identity and reach `READY`.

## 5. One beat: task from card to merge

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

| Stage | `lite` | `standard` | `full` |
|---|---|---|---|
| Rules, hooks, CLI | yes | yes | yes |
| Task cards and verdicts | no | yes | yes |
| Atomic take, lease, claims registry | no | no | yes |
| `task new` / `verdict new` / `merge` | no | yes | yes |

In `standard` the take and release steps are replaced by card and zone discipline.
In `lite` there are no cards or verdicts, only rules, hooks, and the board.

## 6. Claims registry: the race and the lease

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

The remote `claims` branch is the registry and the only distributed mechanical
guarantee. The local cache under `state/` only reflects it and never authorizes a
take by itself. If a push outcome is uncertain after retries, the CLI reports
`CONTENDED` instead of pretending the task is free.

## 7. Verdict and merge: what merge verifies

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

A verdict pins the reviewed commit with its SHA. `merge` refuses a stale verdict,
code changed after the reviewed SHA, and a patch-id mismatch: what was checked is
what lands on `main`. A repeated merge of an already merged task answers
`ALREADY_MERGED`; it never silently re-merges.

## 8. Guardrails and walls: mechanism vs discipline

| Guarantee | Mechanic or discipline | Where it lives | Limit or bypass |
|---|---|---|---|
| One task = one taker | mechanic (git push CAS) | remote `claims` branch (`full`) | needs push access and a reachable remote |
| Protected branches resist force-push/delete | per-device guardrail | `pre-push` hook | `--no-verify`; a device without the kit |
| Commit attribution by device | per-device guardrail | `prepare-commit-msg` hook + email | no email or no hook config |
| Review by another role | discipline (advisory) | workflow + verdict file | self-review is technically indistinguishable |
| Main stays green | soft discipline | merge ritual + green gates | a direct fast-forward push is not blocked |
| One writer per zone | discipline + git conflict | task card write zone | edits outside the zone are not blocked |
| Hard branch and CI rules | hosting side | branch protection and CI | configured outside metronome |

The trust model is one owner and trusted, disciplined agents. Metronome makes the
right behavior convenient and deviation visible; it does not pretend to be an
access-control system or a sandbox.

## 9. Global tool: dispatcher, cache, selfupdate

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

`selfupdate` chooses the numerically latest `v*` tag, verifies `VERSION`, and
replaces the cached kit; old cached versions are not pruned automatically. Danger-
ous `METRONOME_SHARE` or `METRONOME_BIN` values are rejected before any removal.
Projects do not depend on the global tool once installed.

## 10. Dashboard: from state to page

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

The dashboard is an external consumer of the machine contract `board --json`: it
checks the return code first, then parses JSON, and escapes every string. The
renderer ships in the `full` profile. `--serve` binds loopback only; it does not
replace the CLI or become another source of truth.

## 11. Situations: what happened and what to do

| Situation | Meaning | What to do |
|---|---|---|
| `READY` | gates passed | follow the `next:` line |
| `NOT_READY` | a gate failed (install, hooks, device, project, lang) | read the checks, run `doctor`, fix the first failing one |
| foreign `core.hooksPath` | another tool owns hooks; installer did not replace them | keep that tool or resolve the conflict manually; `doctor` reports it |
| `HELD_BY_OTHER` | another owner holds an active lease | take another task or wait; do not force the registry |
| `CONTENDED` | push outcome stayed uncertain after retries | inspect the remote `claims` branch and retry later |
| lease expired | another device may take the task over | send `heartbeat` and push the branch in time |
| `merge` stops | verdict unfilled, code changed after SHA, or patch mismatch | re-review and fix the verdict; do not bypass `merge` |
| Python missing (`full`) | the registry cannot run | install Python or set `METRONOME_PYTHON`; or use `standard` |
| `already uninstalled` | removal is idempotent | nothing to do; exit code `0` |
| unsafe `METRONOME_*` path | path guard refused before deletion | fix the env variable; do not point it at `/`, `$HOME`, or `..` |

For step-by-step commands see `GUIDE.md` and `SETUP.md`; for the rules see
`CORE.md` and `PROJECT.md`.
