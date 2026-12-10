# CORE.md - metronome core rules

The `AGENTS.md` managed block is a router. This file holds the core rules it points
to; project specifics live in `PROJECT.md`, procedures in `docs/<lang>/`.

## 1. Session start

- First time on this device: `.metronome/docs/<lang>/SETUP.md`.
- Your dev-id: `.metronome/config/device` (`id=`), fallback `git config metronome.devId`;
  the shared registry of all ids is `.metronome/config/dev-ids.txt`.
- Confirm the base is green: run the check command from `.metronome/PROJECT.md`.
- Working alongside others? Claim a task in the registry first - never share one task.
- Read only the bundle named in your task card, not the whole repository.

## 2. Hard rules (must)

- Environment: run only the commands from `.metronome/PROJECT.md` (run, test, lint).
- After every file write: parse/smoke-check; the `write` tool can corrupt files.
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

## 3. Task protocol (parallel work across devices)

1. Card first: `agents/<wave>/tasks/<task-id>.md`. The Orchestrator places it on the
   main branch before pickup; it defines the write zone, gates, and dependencies.
2. Branch: `agent/<dev-id>/<task-id>-<topic>` off the main branch.
3. Atomic claim (exactly one winner): `metronome task take <task-id>`. Details in
   `.metronome/docs/<lang>/COORDINATION.md`; backend `.metronome/core/tools/claim.py`.
   A rejected push means the task is taken - do not take it.
4. Read only the bundle listed in the card.
5. While working: update heartbeat/checkpoint regularly and push your branch.
6. Done: gates (`PROJECT.md`) -> verdict APPROVE by another role -> squash-merge ->
   release -> delete the task branch.
7. A stale task (expired lease) is taken over per `COORDINATION.md`.

## 4. Gates

Exact commands and expected results live in `.metronome/PROJECT.md`. Keep CI green
until the next merge. Do not hardcode numbers. If gates fail, fix them in the same task
(no more than 3 iterations), then escalate.

## 5. Review and attribution

- Review is done by another role, never the author. The verdict file
  `agents/<wave>/verdicts/<task-id>.md` records the checked commit SHA, gate commands,
  and return codes.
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
- `.metronome/docs/<lang>/{SETUP,COORDINATION,ROLES,METHODOLOGY}.md` - procedures.
- `.metronome/core/templates/*` - task card, verdict, and other templates.
