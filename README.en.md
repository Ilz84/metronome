# metronome

**A discipline framework for parallel AI-agent work on a single git repository:
one owner, N devices, M agents.**

[Русский](README.md) · **English**

## Imagine that…

Imagine conducting an orchestra where the musicians are AI agents and the score
is your git repository. One agent is already playing its part, another enters off
the beat, a third forgot what the sheet music says, and two of them reach for the
same bar at once. Without a metronome everyone plays at their own tempo: rules
drift between devices, tasks get duplicated, edits collide, and something nobody
reviewed lands on the main branch.

**metronome** is the metronome for that work. It does not compose the music for
you and does not play the part instead of your agents. It keeps the beat: it
slices work into tasks with non-overlapping zones, gives everyone one source of
rules, cues the entrance, requires review by a different role, and pins the
verdict to a specific commit. One owner, N devices, M agents — everyone hears the
same downbeat.

**What it handles best:** several parallel AI sessions and devices over one
personal repository; forgetfulness and rule drift; races where "two agents took
the same task"; edit conflicts; rubber-stamp acceptance and merging unreviewed
code; losing progress when a task moves between devices or agents.

**Boundaries.** This is discipline for trusted agents of one owner, not an
enforcement system or an access manager: multiple accounts and team-level
permissions are out of scope (use ordinary PR review, branch protection, and CI
on the hosting side for that). Metronome makes the right behavior convenient and
deviation visible.

## Instructions

A detailed step-by-step guide for a newcomer on **Linux**, **Windows 11 (Git
Bash)**, and **Termux (Android)**:

- **[GUIDE.md — installation, removal, and working correctly](kit/docs/en/GUIDE.md)**
  - [Installation: globally and into a project](kit/docs/en/GUIDE.md#installation)
  - [Removal: globally and from a project](kit/docs/en/GUIDE.md#removal)
  - [How to work correctly](kit/docs/en/GUIDE.md#how-to-work-correctly)
  - Systems: [Linux](kit/docs/en/GUIDE.md#linux), [Windows 11](kit/docs/en/GUIDE.md#windows-11), [Termux (Android)](kit/docs/en/GUIDE.md#termux-android)
- [SETUP.md — device and project setup](kit/docs/en/SETUP.md)

## Diagrams

How metronome is put together at different levels and what happens in different
situations — see **[DIAGRAMS.md: maps and flows](kit/docs/en/DIAGRAMS.md)**: system
map, the three levels, ownership map, installation, one beat, the `claims`
registry, verdict and merge, guardrails and walls, global tool, dashboard, and a
table of situations.

## Quick start

Global tool — once per machine (user-level, no sudo):

```sh
curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
```

Install into a project — from the root of the git repository (not a subdirectory):

```sh
metronome install . profile=full
```

Without the global tool — from the project root:
`curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- profile=full`
or from a kit checkout: `sh ~/metronome-kit/install.sh install . profile=full`.

**Profiles:** `lite` — rules, hooks, and CLI; `standard` — plus task cards and
verdicts; `full` — plus the `claims` registry for atomic task take (needs
Python). The document language is set by `lang=en` or `lang=ru`.

**Windows 11:** commands run in **Git Bash** from Git for Windows.
**Termux (Android):** keep the project under `~`, not on `/sdcard`; install
`pkg install -y git curl` (and `python` for `full`).

## One beat of work

A short example for `full`; in `standard` the take and release steps are replaced
by card and zone discipline, and in `lite` rules, hooks, and the overview remain:

```sh
.metronome/metronome start                         # READY + next step in next:
.metronome/metronome task new t1 --wave w1 --zone src/
# commit the card to main
.metronome/metronome task take t1                  # CLAIMED / HELD_BY_OTHER
# task branch, edits only in your zone, gates, push, heartbeat
.metronome/metronome verdict new t1 --role Reviewer # APPROVE — a different role
.metronome/metronome merge t1 --branch agent/pc-01/t1
.metronome/metronome task release t1
.metronome/metronome board
```

Every command ends with a `next:` line — the ready next action. A different role
writes the verdict with the SHA of the verified commit; `merge` merges only after
`**APPROVE**` and stops if code changed after verification.

## Removal

```sh
metronome uninstall --yes          # project artifact; agents/ and your files stay
metronome selfuninstall --yes     # global tool; project installs are self-contained
```

Both commands are idempotent (`already uninstalled`, code `0`). Without the global
tool: `sh ~/metronome-kit/install.sh uninstall . --yes` and
`sh ~/metronome-kit/install.sh --global --uninstall --yes`.

## Beware: common traps

- **Do not start a session in the middle.** Run `doctor` and `start` first;
  `NOT_READY` means "fix it first", and `next:` is the next step, not a suggestion.
- **Do not work without a card and a zone.** One task — one card; one zone — one
  writer. Do not overlap another zone and do not edit hot files without the
  Orchestrator role.
- **Do not take a busy task.** `HELD_BY_OTHER` — pick another; `CONTENDED` — retry
  later. Do not rewrite the `claims` branch manually and do not bypass the
  registry.
- **Do not hold a lease on your word.** In `full`, send `heartbeat` and push the
  branch on time, otherwise the lease expires and the task is taken over.
- **Do not accept your own work.** The verdict is written by a different role; do
  not merge with red gates and do not change code after the verified SHA — `merge`
  will stop.
- **Do not bypass guardrails.** `--no-verify`, force-push, and deleting protected
  branches break history; hooks are device guardrails, hard protection lives on
  the hosting side.
- **Do not commit personal files.** `.metronome/config/device` and
  `.metronome/state/` are local; do not copy `config/device` from another device
  and never commit secrets.
- **Do not install into a subdirectory and do not use `/sdcard` on Termux.**
  Install at the git repository root; `/sdcard` loses executable bits needed by
  hooks.
- **Do not treat metronome as a nanny.** It does not enforce, does not split
  multiple accounts, and does not replace tests, CI, or hosting rules; it is a
  methodology for trusted, disciplined agents.
- **Do not delete manually with `rm -rf`.** Use `metronome uninstall` or
  `metronome selfuninstall`: they preserve user files, `agents/`, and history,
  print leftovers, and refuse dangerous paths.

---

License: MIT — see `LICENSE`.
