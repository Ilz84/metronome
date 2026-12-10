# METHODOLOGY.md - how work is done

Cycle: **strategy -> plan -> execution with self-prompting -> verification**. Work
is sliced into independent **write zones** that run in parallel.

## 1. Wave

A wave is a package of tasks for one backlog item. The Orchestrator:

1. reads the project backlog/plan (see `PROJECT.md`);
2. slices the item into tasks with non-overlapping write zones;
3. opens a card `agents/<wave>/tasks/<task-id>.md` on the main branch for each;
4. makes sure no two tasks share a zone.

## 2. Task

- The reading bundle comes from the card (AGENTS.md, `PROJECT.md`, specific files).
  Do not read the whole repository for one task.
- Branch `agent/<dev-id>/<task-id>-<topic>`; in `full`, claimed through the registry
  (`COORDINATION.md`); in `standard`, the card is the coordination.
- Execute with self-prompting: first a rough working skeleton, then refinement.
- One writer per zone; you do not touch hot files.

## 3. Verification and verdict

- The gates from `PROJECT.md` are green; CI is green.
- The verdict comes from **another role**: `agents/<wave>/verdicts/<task-id>.md`
  (SHA + commands + codes). One writer per file.
- APPROVE -> squash-merge -> release -> delete the task branch.
- The Orchestrator assembles the wave journal from the verdicts (not everyone
  writing into one file).

## 4. Self-prompting (executor checklist)

- [ ] Understood the card's goal and its DoD.
- [ ] Checked the write zone (my files; I do not touch others').
- [ ] Built the minimal working version.
- [ ] Ran the gates; if they fail, fix it right here (<=3 iterations), then escalate.
- [ ] Recorded the verdict trigger (what the reviewer should check).

## 5. Parallelism

- Tasks in one wave are independent; on a shared dependency, the blocking one goes first.
- Two tasks on one PC - use `git worktree`.
- Synchronization points are only merge and, in `full`, the registry; no "sync calls".

## 6. Errors and escalation

- Failure after 2-3 attempts is not heroism but escalation (to the Orchestrator/owner).
- Is the problem reproducible? Open a task; do not "quietly fix" it in someone else's zone.
- Any process rule changes in **one** place (the doc), then `.metronome/metronome upgrade`.
