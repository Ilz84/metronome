# PROJECT.md - project specifics

> Fill in this file for your project. The whole "hard" core (AGENTS.md and docs/)
> refers here for specifics - that is how one mechanism works in any project.
> On update (.metronome/ is overwritten) this file lives in .metronome/; keep it
> under version control together with the project.

## 1. About the project

- **Name:** <…>
- **Purpose (one paragraph):** <…>
- **Audience/language of user-facing strings:** <…>
- **Invariants (what must not break):** <…>

## 2. Environment and commands (mandatory)

Describe the exact commands. The core forbids agents to run anything outside this
list.

- **Install dependencies:** <…>
- **Run/build:** <…>
- **Tests:** <…>
- **Lint/format:** <…>
- **Smoke/self-test:** <…>
- **Parse check after a file write:** <…> (e.g. `python -m py_compile <file>`)

> If the runtime/dependency manager is unusual (uv, npm, cargo…), state it here,
> in one command. The mechanism is not tied to any language.

## 3. Branches and protection

- **Main branch:** <master | main | …>
- **Task registry branch:** claims (`full` profile only)
- **Protected branches** (the `.metronome/core/hooks/pre-push` hook): <master main claims>
  (file `.metronome/config/protected`, one branch per line; the transitional
  fallback is `git config metronome.protected "master main claims"`)
- **Task branch scheme:** `agent/<dev-id>/<task-id>-<topic>`

## 4. Acceptance gates (DoD)

List the commands that must be green before merge, and the expected result:

- [ ] <command> -> <expected result/code>
- [ ] green CI (if configured)

## 5. Hot files (edited only by the Orchestrator)

- <CHANGELOG.md>
- <backlog/plan.md>

## 6. Backlog and plans

- **Project backlog/plan:** <PLAN.md>
- **Where task cards live:** `agents/<wave>/tasks/<task-id>.md` (`standard`/`full`;
  `lite` has no cards)
- **Where verdicts live:** `agents/<wave>/verdicts/<task-id>.md` (`standard`/`full`)

## 7. Device registry

- `full` profile only: `.metronome/config/dev-ids.txt` (add your id before the first work).
- On the device: `.metronome/config/device` (`id=`, `email=`); transitional fallback —
  `git config metronome.devId/email`.
