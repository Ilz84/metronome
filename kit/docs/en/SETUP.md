# SETUP.md - device and project setup

Done **once per device**. Only git is required (on Windows, the **Git Bash**
bundled with git).

## 1. Quick start

Install the kit into your project with one command:

```sh
git clone --depth 1 https://github.com/Ilz84/metronome.git /tmp/metronome
```

```sh
cd /path/to/your/project
sh /tmp/metronome/install.sh install .
```

The `install` command copies the kit, then sets up this device: it generates a
readable `id` (for example `brisk-otter-42`), takes `email=` from git, fills
`.metronome/PROJECT.md` with detected commands and gates, enables the hooks when
`core.hooksPath` is free, and finishes with `.metronome/metronome doctor` ->
`result: READY`. Then it prints the commit/push commands (or asks on a
terminal). Use `profile=` and `lang=` to choose the profile (`lite`,
`standard`, `full`) and the document set; the default is `standard` / `en`.

## 2. Another device (`init`)

The project artifact (`.metronome/` and `AGENTS.md`) is committed once and shared;
device identity is local and gitignored. On a second device, after the first push:

```sh
git pull
.metronome/metronome init
```

`init` is idempotent: it never overwrites an existing `id` or a filled
`.metronome/PROJECT.md`. Useful flags: `--id`, `--email`, `--project` (refill
from an edited template, keeping `PROJECT.md.bak`), `--no-fill`, `--force`
(change an id). The email order is `email=` in `.metronome/config/device`, then
`git config --get user.email`, then `git config --global --get user.email`, then
a prompt, then empty (email is optional and does not block `doctor`).

## 3. Device identity

Device identity is canonical in `.metronome/config/device` (`id=`, `email=`); git
config `metronome.*` is only a transitional fallback. The
`.metronome/core/hooks/prepare-commit-msg` hook reads `email=` from this file; if
the file or the field is missing, it falls back to `git config metronome.email`,
then `git config metronome.noreply` (canonical `ID+login` gets
`@users.noreply.github.com` appended); if none is set, no trailer is added.

With `profile=full`, `init` adds the generated id to
`.metronome/config/dev-ids.txt` - the shared registry of all device ids (do not
reuse someone else's id: a shared id breaks remote co-ownership coordination).

## 4. Hooks

The `.metronome/core/hooks/pre-push` hook protects the history of protected
branches. If `core.hooksPath` was free, `install`/`init` already enabled it.
Otherwise do this:

```sh
git config core.hooksPath .metronome/core/hooks
```

**Check:** `sh .metronome/core/hooks/pre-push </dev/null` must not fail; the real
trigger is a forced `git push` to a protected branch.

> **Important.** `core.hooksPath` does **not** merge with `.git/hooks` or with
> third-party hook managers (husky/lefthook/pre-commit). If they are already in
> use, the installer warns and does **not** enable the hooks; then either keep the
> protection as a rule or wire the hook chain manually. `.metronome/metronome doctor`
> reports this.

Also list the protected branches in `.metronome/config/protected` (one per line;
the hook reads this file, the transitional fallback is `git config metronome.protected`):

```
master main claims
```

## 5. Agent tool compatibility

The root is `AGENTS.md` (the standard read by Codex, Claude Code, Gemini CLI,
Aider, Cursor). If your tool looks for another name, make a thin shim:

```sh
ln -s AGENTS.md CLAUDE.md        # Claude Code/Anthropic
# .cursorrules / GEMINI.md - likewise, with one line "see AGENTS.md"
```

Do not duplicate rules in shims - only link to AGENTS.md.

## 6. Attribution (multiple devices - one account)

- The `Co-Authored-By: Agent <…>` trailer is added by the
  `.metronome/core/hooks/prepare-commit-msg` hook, using the email order above.
- To fold different device emails into one canonical identity, use
  `.mailmap` (see `git help mailmap`).

## 7. Merge serialization

`full` profile only: merge queue is unavailable to a personal repository;
serialization comes from the non-overlapping write zones and atomic claim by
construction, the merge ritual, and optional server rules - see
`.metronome/docs/<lang>/COORDINATION.md` §8. With `standard`, cards and non-overlapping
write zones are the serialization; there is no registry. The `full`-profile registry
needs a Python interpreter: the CLI tries `python3`, then `python`, and a caller can pin
one by exporting `METRONOME_PYTHON` (e.g. a venv) - handy on hosts without a global
`python3` (Windows/Git Bash).

## 8. Check, PROJECT.md, uninstall

Check readiness at any time:

```sh
.metronome/metronome doctor
```

Expected: `result: READY` with all checks `[ok]`; before setup the command prints
`NOT_READY` and the fix commands. `PROJECT.md` is auto-filled by `init`; review
the `Auto-filled by metronome init` block and refine the purpose, gates and hot
files - the core refers to this file.

Removal is `metronome uninstall [target] [--yes]` with the global tool (or
`sh install.sh uninstall [target] [--yes]` from a kit checkout). On a terminal
it asks for confirmation, `--yes`/`-y` skips the prompt, and non-interactive
use (scripts/CI) proceeds without prompting. The metronome-owned zone is
removed while user files (`PROJECT.md`, `config/`, `state/`) and `agents/` are
preserved; a repeat run reports `already uninstalled` and exits 0.

## 9. Global command (optional)

Install the tool once per machine (user-level, no sudo), then use `metronome`
from any directory. The network entry is `bootstrap.sh` from the moving `latest`
tag (always the latest release):

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
```

In a project `metronome install` runs the same flow as `install.sh install .`;
inside an installed project `metronome` forwards to `.metronome/metronome`;
`metronome selfupdate` refreshes the tool cache; `metronome version` shows the
tool and project versions (and drift). `metronome selfuninstall` removes the
tool (dispatcher and cache; project installs are self-contained);
`sh install.sh --global --uninstall` is the offline equivalent. Remove the
`~/.local/bin` line from your shell profile if you added it. Overrides:
`METRONOME_SHARE`, `METRONOME_BIN`, `METRONOME_URL`.

## 10. Termux (Android)

Keep the project under the Termux home (`~`), not on shared storage: `/sdcard`
does not preserve executable bits reliably, and git hooks need them. Install
the prerequisites and set your git identity:

```sh
pkg update && pkg install -y git curl
# only for profile=full (the claim registry):
pkg install -y python
git config --global user.name  "Your Name"
git config --global user.email "you@example.com"
```

Inside the project, install from a kit checkout (works offline; uses the same
`install.sh` as every other platform):

```sh
git clone --depth 1 https://github.com/Ilz84/metronome.git ~/metronome-kit
sh ~/metronome-kit/install.sh install "$(git rev-parse --show-toplevel)"
```

The one-liner from the moving `latest` tag is the shorter path:

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh
```

On a second device: `git pull && sh .metronome/metronome init`. The optional
global tool works too: `bootstrap.sh --global`, then add `~/.local/bin` to
`PATH` (for example `export PATH="$HOME/.local/bin:$PATH"` in `.bashrc`).
