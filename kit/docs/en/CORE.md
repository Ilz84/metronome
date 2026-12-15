# CORE.md - metronome core rules

The `AGENTS.md` managed block is a router. This file holds the core rules it points
to; project specifics live in `PROJECT.md`, procedures in `docs/<lang>/`.

## 1. Session start

- First time on this device: `.metronome/docs/<lang>/SETUP.md`.
- Your dev-id: `.metronome/config/device` (`id=`), fallback `git config metronome.devId`.
  The shared id registry `.metronome/config/dev-ids.txt` ships only with `profile=full`.
- Confirm the base is green: run the check command from `.metronome/PROJECT.md`.
- Working alongside others? In `full`, claim a task in the registry first - never share
  one task. In `standard`/`lite` there is no registry: cards and write zones are the
  coordination, and the "one task" rule is discipline, not a distributed lock.
- Read only the bundle named in your task card, not the whole repository.

## 2. Hard rules (must)

- Environment: run only the commands from `.metronome/PROJECT.md` (run, test, lint).
- After every file write: run the parse/smoke-check named in `.metronome/PROJECT.md`.
- Boundaries: touch paths inside the project only; shell only from the allowlist.
- User-facing strings: language of the project audience, no jargon or stack traces.
- Privacy: private repository content never goes to external APIs/search/LLMs
  without the owner's permission.
- One writer per zone. Hot files (CHANGELOG, backlog - see `PROJECT.md`) are edited only
  by the Orchestrator; prepare CHANGELOG entries in your branch, the Orchestrator merges.
- One rule, one place. Changing a process means updating the document, not copying it.
- No new runtime dependencies without the owner's decision.
- Never: `force-push`; delete protected branches; tags/GitHub Releases without the
  owner's approval; commit secrets or personal configs.

## 3. Task protocol (standard and full)

`lite` ships rules, hooks and the CLI but no cards/verdicts. The protocol below is
for `standard` and `full`; the registry steps are `full` only.

1. Card first: `agents/<wave>/tasks/<task-id>.md`. The Orchestrator places it on the
   main branch before pickup; it defines the write zone, gates, and dependencies.
2. Branch: `agent/<dev-id>/<task-id>-<topic>` off the main branch.
3. `full` only - atomic claim (exactly one winner): `metronome task take <task-id>`.
   Details in `.metronome/docs/<lang>/COORDINATION.md`; backend
   `.metronome/core/tools/claim.py`. A rejected push means the task is taken - do not
   take it. In `standard` the card itself is the coordination; there is no lock.
4. Read only the bundle listed in the card.
5. While working (`full`): update heartbeat/checkpoint regularly and push your branch.
6. Done: gates (`PROJECT.md`) -> verdict APPROVE by another role -> squash-merge ->
   release -> delete the task branch.
7. `full` only: a stale task (expired lease) is taken over per `COORDINATION.md`.

## 4. Gates

Exact commands and expected results live in `.metronome/PROJECT.md`. Keep CI green
until the next merge. Do not hardcode numbers. If gates fail, fix them in the same task
(no more than 3 iterations), then escalate.

## 5. Review and attribution

- Review (`standard`/`full`) is done by another role, never the author. The verdict
  file `agents/<wave>/verdicts/<task-id>.md` records the checked commit SHA, gate
  commands, and return codes. `lite` has no verdict step.
- Single account: GitHub approve is unavailable, so acceptance = green gates + verdict.
  A PR is optional.
- Attribution: branch `agent/<dev-id>/...` plus the `Co-Authored-By` trailer (set by
  the hook). Keep the main branch green by merge discipline; this is a soft
  invariant, backed by ritual and optional server rules. The pre-push hook protects
  history; direct pushes to the main branch stay forbidden.
- One account. Multiple accounts are out of scope for the kit; for other people,
  use normal PR review and branch protection (outside metronome).

## 6. Where to look

- `.metronome/PROJECT.md` - project specifics, commands, gates, hot files.
- `.metronome/core/CORE.md` - this file (core rules).
- `.metronome/docs/<lang>/SETUP.md` - device/project setup (all profiles).
- `.metronome/docs/<lang>/GUIDE.md` - step-by-step guide: installation, removal, day-to-day use (all profiles).
- `.metronome/docs/<lang>/{METHODOLOGY,ROLES}.md` - process docs (`standard`/`full`).
- `.metronome/docs/<lang>/COORDINATION.md` - registry and merge serialization (`full`).
- `.metronome/core/templates/{task-card,verdict}.md` - process templates (`standard`/`full`).
- `metronome board` - read-only wave board (tasks/verdicts/claims) with an
  approved/rejected/pending breakdown; pick the next action.
  `metronome board --json` - the same snapshot as pure JSON (rc 0) for dashboards/scripts.
