# GUIDE.md — installation, removal, and working correctly

This is a step-by-step guide for someone who sees metronome for the first time. It
covers Linux, Windows 11, and Termux (Android): how to install the tool globally,
how to install metronome into a project, how to remove it, and how to work with it
without common mistakes.

Inside an installed project the command is available as `.metronome/metronome ...`;
if the global tool is installed, the short form `metronome ...` works inside a
project. The examples below use `metronome`; without the global tool replace it
with `.metronome/metronome` inside a project or run
`sh ~/metronome-kit/install.sh ...` for installation and removal.

## Installation

Metronome pulls no services and installs no dependencies into your project: it
needs only `git` (and Python for `full`) and one remote repository you can push
to. One project — one owner; multiple accounts are not supported.

The `curl` examples below use the moving `latest` tag: it always points to the
latest release commit.

### Linux

**Global tool.** Install `git` and `curl` with your package manager (the example
below is for Debian/Ubuntu), then run:

```sh
sudo apt install -y git curl
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
export PATH="$HOME/.local/bin:$PATH"
metronome version
```

The `PATH` line lets your shell find the command; if you do not use bash, add it
to your shell profile instead. Check: `metronome version` prints the tool version.

**Project.** Change to the root of the git repository (not a subdirectory) and
install metronome:

```sh
cd ~/projects/my-app
metronome install . profile=full
```

`profile=full` enables the task registry and requires Python (`python3` or
`python`). If Python is not available or the registry is not needed, use
`profile=standard` (the default) or `profile=lite`. For the Russian document set,
add `lang=ru` (the default is `lang=en`).

### Windows 11

**Preparation.** Install Git for Windows and open **Git Bash** (not PowerShell or
cmd): it provides `git`, `sh`, and `curl`. Run every command below in Git Bash.

**Global tool.** Run:

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
export PATH="$HOME/.local/bin:$PATH"
metronome version
```

**Project.** Change to the root of the git repository and install metronome:

```sh
cd ~/projects/my-app
metronome install . profile=full
```

In Git Bash the path `~/projects/my-app` maps to your home directory (for example
`/c/Users/you/projects/my-app`); you can also change to the explicit path
`cd /c/Users/you/projects/my-app`. Do not run the installer from PowerShell/cmd. For
`full` you need Python 3 in `PATH`; if it is missing, choose `profile=standard` or
install Python and restart Git Bash.

### Termux (Android)

**Preparation.** Keep the project in the Termux home directory (`~`), not on
`/sdcard`: shared storage does not preserve executable bits reliably, and git
hooks need them. Install the packages and set your git identity:

```sh
pkg update && pkg install -y git curl
pkg install -y python
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

The `pkg install -y python` line is needed only for `profile=full`; for `standard`
and `lite` you can skip it.

**Global tool.** Run:

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
export PATH="$HOME/.local/bin:$PATH"
metronome version
```

**Project.** Change to the project under `~` and install metronome:

```sh
cd ~/my-app
metronome install . profile=full
```

Do not use `/sdcard` or shared folders: the project and its `.git` must live under
`~`.

### After installing into a project

The installer creates the local device identity (`.metronome/config/device`), fills
`.metronome/PROJECT.md`, enables hooks if `core.hooksPath` is free, and runs
`.metronome/metronome doctor`. Wait for `result: READY`; if it says `NOT_READY`,
run `.metronome/metronome init` and fix the hints. Then commit the project artifact
and push:

```sh
git add .metronome AGENTS.md
git commit -m "chore: install metronome"
git push origin main
```

`config/device` and `.metronome/state/` are local: they are listed in
`.metronome/.gitignore` and are not committed. On a second device, after the push,
run `git pull && .metronome/metronome init`.

**Without the global tool.** If you do not want to install `metronome` into the
system, install the project directly from a kit checkout (works offline):

```sh
git clone --depth 1 https://github.com/Ilz84/metronome.git ~/metronome-kit
sh ~/metronome-kit/install.sh install . profile=full
```

The online option without a kit checkout is to run this from the project root:
`curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- profile=full`
(add `lang=ru` if needed).

## Removal

Removal happens at two independent levels: the project artifact and the global
tool. Both are idempotent: a repeat run prints `already uninstalled` and exits with
code `0`.

### Remove from a project

With the global tool — from anywhere inside the project:

```sh
metronome uninstall --yes
```

Without `--yes` a terminal asks one `y/N` question; scripts and CI are not
prompted. You can pass the target explicitly:
`metronome uninstall /path/to/project --yes` (it must be the repository root, not
a subdirectory).

Without the global tool — from a kit checkout:

```sh
sh ~/metronome-kit/install.sh uninstall . --yes
```

What is removed: `.metronome/core/`, `.metronome/docs/`, `.metronome/metronome`,
`.metronome/manifest.txt`, the managed block in `AGENTS.md`, and the restored
`core.hooksPath` (if it was ours). What stays: `.metronome/PROJECT.md`,
`.metronome/config/`, `.metronome/state/`, the `agents/` directory, your files, git
history, and the `claims` branch on the remote. The installer prints `removed:` and
`kept:` and a leftover check.

On Linux, Windows 11 (Git Bash), and Termux the commands are the same; in Termux
run from `~`, not from `/sdcard`.

### Remove the global tool

Removes only the tool itself (the dispatcher `~/.local/bin/metronome` and the cache
`~/.local/share/metronome`); project installs remain self-contained.

```sh
metronome selfuninstall --yes
```

The offline equivalent without an installed dispatcher — from a kit checkout:

```sh
sh ~/metronome-kit/install.sh --global --uninstall --yes
```

On a terminal without `--yes` there is one `y/N` question. Dangerous values of
`METRONOME_SHARE` and `METRONOME_BIN` (an empty path, a relative path, `..`, `/`, a
drive root, or `$HOME`) are rejected before removal with code `1` and a `next:`
line. After removal, delete the `~/.local/bin` line from your shell profile
(`~/.bashrc`) if you added it yourself; `~/.local/bin` may be used by other
programs, so remove only your line. On Windows 11 this is `~/.bashrc` in Git Bash;
on Termux — `~/.bashrc`; on Linux — your shell profile.

## How to work correctly

Metronome is a metronome, not the composer: it keeps the beat, but you and your
agents play the part. Working correctly means small tasks in separate branches,
one writer per zone, review by a different role, and merging only after a verdict.

### Profiles

| Profile | What it installs | Best for |
|---|---|---|
| `lite` | rules in `AGENTS.md`, hooks, CLI | one agent or a simple project |
| `standard` | + task cards, verdicts, METHODOLOGY/ROLES | parallel agents without a registry |
| `full` | + the `claims` registry and `COORDINATION`, needs Python | multiple devices and agents, atomic take |

If unsure, start with `standard`; enable `full` when several agents or devices
actually work at the same time. You can switch profiles later:
`sh ~/metronome-kit/install.sh update . profile=full`; user files and history are
preserved.

### One beat of work

One beat is one task from card to merge. Example for `full` (in `standard` the
`task take`, `heartbeat`, and `release` steps are replaced by card and zone
discipline; in `lite` there are no cards or verdicts):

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

Every command prints `next:` as its last line — the ready next action; follow it.
`metronome task take` prints `CLAIMED`, `HELD_BY_OTHER` (the task is taken — do not
take it, pick another), or `CONTENDED` (a race — retry later); in `full`, heartbeat
and branch pushes are mandatory, otherwise the lease expires.

The verdict is written by a different role, not the author; it must contain the SHA
of the verified commit, the gate commands, and the decision `**APPROVE**` or
`**REJECT**`. `metronome merge` merges only after APPROVE and stops if someone
changed code after the verified SHA.

### Multiple devices

The first clone installs and commits `.metronome/` and `AGENTS.md`. Other devices,
after `git pull`, run `.metronome/metronome init`: a local `id` is created (do not
copy `config/device` from another device!), `PROJECT.md` is filled, and `doctor` is
checked.

In `full`, the `claims` branch on the remote is the only source of truth for who
took a task; do not delete or rewrite it manually. An expired lease can be taken
over via `metronome task take`, preserving the checkpoint; details are in
`COORDINATION.md`.

Work in separate branches `agent/<dev-id>/<task-id>-<topic>` and do not touch other
people's branches; after `release`, delete the task branch.

### Updating

Update the core in a project (user files `PROJECT.md`, `config/`, `state/` are
preserved):

```sh
sh ~/metronome-kit/install.sh update .
metronome selfupdate
```

`sh ~/metronome-kit/install.sh update .` updates the project from a kit checkout;
`metronome selfupdate` updates the global tool to the latest tag;
`metronome selfupdate --check` only shows the available tag. After updating, check
`.metronome/metronome doctor`.

## If something goes wrong

- `NOT_READY` or `[!]` in `doctor`: run `metronome doctor` and follow the `next:`
  lines; most often an occupied `core.hooksPath` (husky/lefthook/pre-commit) or
  missing Python for `full` is in the way.
- `HELD_BY_OTHER` (code `2`): another agent holds the task — pick another one, do
  not force a takeover. `CONTENDED` (code `3`): a push race — retry later.
- Windows 11: run commands in Git Bash; if `python` is missing for `full`, install
  Python 3 or choose `profile=standard`; if needed, pin the interpreter via
  `METRONOME_PYTHON`.
- Termux: the project must be under `~`, not on `/sdcard`; install
  `pkg install -y git curl`, and for `full` — `pkg install -y python`.
- Removal: if the installer printed `kept:` or `residual:`, it honestly listed the
  preserved user files and traces; remove them manually only if they are truly not
  needed. Metronome does not rewrite git history or the `claims` branch.
- Do not delete `.metronome/` with `rm -rf`: use `metronome uninstall` or
  `metronome selfuninstall` — they preserve your files and refuse dangerous paths.
