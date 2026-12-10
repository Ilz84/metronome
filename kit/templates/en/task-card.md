# Task: <task-id>

- **Wave:** <wave>
- **Executor role:** <Executor | Fixer | …>
- **Write zone (files/directories):** <…>  <!-- the Orchestrator never assigns overlapping zones -->
- **Dependencies:** <task-id | none>
- **Plan/backlog item:** <link>

> The **Orchestrator** places this card on the main branch before the task is
> claimed. The "owner" and "branch" fields are filled in on claim.

## Goal / result (one paragraph)

<what should be produced>

## Reading bundle (only this)

- AGENTS.md, `.metronome/PROJECT.md`
- <specific task files>

## Acceptance gates (DoD)

- [ ] <command> -> <expected result/code>
- [ ] green CI

## Owner and branch (filled in on claim)

- **Owner (dev-id):** <…>
- **Branch:** `agent/<dev-id>/<task-id>-<topic>`
