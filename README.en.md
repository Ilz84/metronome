# metronome

**A discipline framework for parallel AI-agent work** on a single git
repository: one owner, N devices, M agents.

[Русский](README.md) · **English**

metronome installs into any git project **with a single command**. It gives
agents a shared source of rules (`AGENTS.md`), a way to slice work into
conflict-free tasks, an independent acceptance ritual, and coordination between
devices. Below are short sections; expand the one you need right now.

<details>
<summary><b>1. Why this, and for whom</b></summary>

**Why.** So that several AI sessions (and you) work on one repository
predictably: the same rules on every device, tasks with non-overlapping write
zones, acceptance by a different role — and no "two agents took the same thing."

**For whom.**

- **One person** — the repository owner and sole judge of acceptance.
- **N devices** — your machines (desktop, laptop, server); any number of clones
  of one remote with shared history.
- **M agents** — parallel AI sessions; each has its own `dev-id` and role.

**Boundaries.** Metronome targets **one** VCS account. Splitting rights between
people and multiple accounts is out of scope: for teamwork there are ordinary
PR review and branch protection on the hosting side.

</details>

<details>
<summary><b>2. Capabilities</b></summary>

- **One source of rules.** A managed block in `AGENTS.md` — read by different
  agents (Codex, Claude Code, Gemini CLI, Cursor, Aider).
- **Waves and task cards.** Work is sliced into independent write zones; a card
  defines the zone, gates, and dependencies — parallel tasks do not conflict.
- **Roles.** Orchestrator, Implementer, Reviewer, Researcher, Designer; review
  is done by a **different** role, not the author.
- **Verdicts.** Acceptance by gates bound to the SHA of the verified commit —
  "what was verified is what got merged."
- **Atomic task take** (profile `full`). A registry on plain `git push`
  (compare-and-swap): a task is taken by exactly one agent, with no broker and
  no `gh`.
- **Board `metronome board`.** A one-command view of the wave: tasks, verdicts,
  claims; `--json` — a machine-readable slice for scripts.
- **Hook guardrails.** `pre-push` protects branches from force-push and
  deletion; `prepare-commit-msg` stamps device attribution into the commit.
- **Profiles `lite` / `standard` / `full`.** From lightweight rules to the full
  registry of atomic task take — pick the profile in the installation section.
- **No dependencies.** Installed and removed by a single script on `git`; on
  Windows commands run in the **Git Bash** shell — it installs nothing into your
  project.

</details>

<details>
<summary><b>3. Installation — three steps</b></summary>

Metronome **installs nothing** and pulls no dependencies — it only copies its own
files into the project. All it needs is **git**. On Windows commands run in the
**Git Bash** shell: it is part of the **Git for Windows** package (which also
provides `sh`), so there is nothing to install separately.

**Step 1. Download the kit.**

```sh
git clone --depth 1 https://github.com/Ilz84/metronome.git /tmp/metronome
```

*Optional:* the global command is installed once per machine (user-level, no
sudo); afterwards `metronome install` is enough inside a project:

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/v0.2.4/bootstrap.sh | sh -s -- --global
```

**Step 2. Install into your project.**

```sh
cd /path/to/your/project
sh /tmp/metronome/install.sh install . profile=full lang=ru
```

`profile=` chooses how much machinery to install; `lang=` — the document set.
`.` — the project directory (any other path works).

**Termux (Android):** keep the project under the Termux home (`~`), not on
`/sdcard`; install `pkg install -y git curl`. Details —
`kit/docs/en/SETUP.md` §10.

| Profile | What it includes | Available commands |
|---|---|---|
| `lite` | rules in `AGENTS.md`, hooks, CLI | `start`, `doctor`, `status`, `board`, `lang`, `upgrade` |
| `standard` *(default)* | + task cards, verdicts, METHODOLOGY/ROLES | lite + `task new`, `verdict new`, `merge` |
| `full` | + `claims` registry (atomic take), COORDINATION, dev-ids.txt | standard + `task take`/`heartbeat`/`release`/`list` |

`full` requires Python (`python3` or `python`) for the registry. You can switch
profiles later — `sh install.sh update . profile=full`; your files and history
stay. The `install` command also creates the device identity and fills
`PROJECT.md`; `--no-init` skips that, `--id=`/`--email=` set values explicitly.

**Step 3. Commit and push.**

The installer has already created the device identity (`config/device`), filled
`.metronome/PROJECT.md`, run `doctor`, and printed (or run after `y` on a
terminal) these commands:

```sh
git add .metronome AGENTS.md
git commit -m "chore: install metronome"
git push origin main
```

`config/device` and `state/` are already in `.metronome/.gitignore` — they are not
committed. On other devices, after the push: `git pull && .metronome/metronome init`
— `init` creates the local identity and brings the clone to `READY`.

Done. From now on a session begins with `.metronome/metronome start`.

> The installer touches exactly two things in a project: the `.metronome/`
> directory and the managed block in `AGENTS.md`. Hooks are enabled only if
> `core.hooksPath` is free — otherwise the installer warns and does not touch
> existing hooks.

</details>

<details>
<summary><b>4. A simple example: one edit from task to merge</b></summary>

Scenario: one edit in `src/`, the `full` profile (registry), one agent `pc-01`.
The commands and key output are shown.

```sh
# Session start: state and a hint for the next step
.metronome/metronome start                       # READY + next: ...

# 1. The Orchestrator creates a task card and puts it into main
.metronome/metronome task new t1 --wave w1 --zone src/
git add agents/ && git commit -m "card(t1)" && git push origin main

# 2. The Implementer atomically takes the task (a task is taken by exactly one)
.metronome/metronome task take t1
#   CLAIMED t1 by pc-01
#   next: git checkout -B agent/pc-01/t1 origin/main
git checkout -B agent/pc-01/t1 origin/main

# 3. Works in its zone and keeps a checkpoint
#   ...edits src/...
git add -A && git commit -m "feat(t1): ..." && git push -u origin agent/pc-01/t1
.metronome/metronome task heartbeat t1 --progress "gates green"

# 4. A different role writes the verdict (not the author)
.metronome/metronome verdict new t1 --role Reviewer   # agents/<wave>/verdicts/<task-id>.md
#   fill in the gates table and the decision line: **APPROVE**; commit to the task branch

# 5. Merge and finish
.metronome/metronome merge t1 --branch agent/pc-01/t1
#   MERGED t1 -> main (squash @...)
.metronome/metronome task release t1
git push origin --delete agent/pc-01/t1 && git branch -D agent/pc-01/t1

# At any time — a view of the wave
.metronome/metronome board
```

> The example is for the `full` profile (with the registry). `standard` has no
> registry: instead of `task take` / `heartbeat` / `release`, coordination is
> cards and non-overlapping write zones. `lite` has no cards either — only
> rules, hooks and the wave view.

</details>

<details>
<summary><b>5. Commands (cheat sheet)</b></summary>

Installer:

```sh
sh install.sh install   [target] [profile=lite|standard|full] [lang=en|ru] [--commit|--push] [--no-init] [--dry-run]
sh install.sh update    [target] [profile=...] [lang=...] [--dry-run]
sh install.sh status    [target]
sh install.sh uninstall [target]
```

CLI — `.metronome/metronome`:

| Command | What it does |
|---|---|
| `start` | enter a session: state and the next step |
| `doctor` | readiness diagnostics (gates) |
| `init` | set up this device: `config/device`, `PROJECT.md`, `doctor` |
| `status` | installation snapshot (offline) |
| `board [--json]` | view of the wave: tasks, verdicts, claims |
| `task new <id> --wave <w> --zone <paths>` | task card (`standard`+) |
| `task take <id>` | atomically take a task (`full`) |
| `task heartbeat <id>` | renew the claim and checkpoint (`full`) |
| `task release <id>` | release a task (`full`) |
| `task list` | active claims (`full`) |
| `verdict new <id>` | verdict card (`standard`+) |
| `merge <id>` | serialized squash-merge (`standard`+) |
| `lang [<l>]` | show or change the document language |
| `upgrade [<kit-dir>]` | update the installation from the kit |

Every command prints `next:` as its final line — the ready next action.

</details>

<details>
<summary><b>6. Update and removal</b></summary>

```sh
sh /tmp/metronome/install.sh update .      # update the core (does not touch your files)
sh /tmp/metronome/install.sh uninstall .   # remove the kit
metronome uninstall                        # the same with the global command
metronome selfuninstall                    # remove the global command itself
```

`update` overwrites only the core; `PROJECT.md`, `config/` and `state/` are left
untouched. `uninstall` reverts what the installer itself did (the block in
`AGENTS.md`, the directory, `core.hooksPath`), and prints a leftover check.
History and the `claims` branch on the remote are not rewritten — it reports
that too. `metronome uninstall` works from anywhere in the project and is
idempotent (a repeat run prints `already uninstalled`, exit code 0);
`agents/` and your files are preserved. `metronome selfuninstall` removes only
the dispatcher and cache — project installs are self-contained; the offline
equivalent is `sh install.sh --global --uninstall`.

</details>

<details>
<summary><b>7. Honestly: mechanism and discipline</b></summary>

Metronome makes the right behavior convenient and deviation visible, but it
barely enforces anything. The threat model is **trusted, disciplined agents of
one owner**; we defend against forgetfulness and races, not against malice.

- The only distributed **mechanical** guarantee is atomic task take
  (`git push` compare-and-swap in the `claims` branch, profile `full`).
- Hooks (`pre-push`, `prepare-commit-msg`) are **guardrails** on the device:
  they can be bypassed with `--no-verify`. Hard branch protection lives on the
  hosting side.
- The verdict is **advisory**; "the main branch is always green" is a **soft**
  invariant: it is upheld by the merge ritual and, optionally, by repository
  rules.

More detail — in `DESIGN.md`.

</details>

---

License: MIT — see `LICENSE`.
