# ROLES.md - agent roles

A role is not a separate process but a **function** of the agent in the current
task. One agent can switch roles between tasks, but **during acceptance the author
and the reviewer are different roles**. Roles do not write code around write zones.

## Orchestrator (coordinator)

- Plans the task wave, slices it into independent write zones.
- Places task cards on the main branch **before** pickup.
- In `full`, maintains the `claims` registry; in `standard`, resolves zone conflicts
  through cards.
- Edits **hot files** (CHANGELOG, backlog - the list is in `PROJECT.md`).
- Performs final acceptance of the wave and assembles the journal from verdicts.
- The **only** one who merges hot files.

## Executor

- In `full`, claims a task in the registry; in `standard`, takes the card. Works on
  branch `agent/<dev-id>/…`.
- Keeps heartbeat and checkpoint, reads only the task bundle.
- Passes the gates, **squash-merges their own task only after an APPROVE verdict**.
- Prepares CHANGELOG entries in their branch; the Orchestrator merges them.

## Fixer

- Like an Executor, but for narrow fixes/fixes after review.
- Does not do discovery and does not make architectural decisions.

## Investigator

- Reconnaissance over code and external sources; returns findings with references.
- **Privacy:** does not send private repository content to external APIs/search/LLMs
  without the owner's permission.

## Verifier / Reviewer

- Checks the task of **another role** against the gates; writes the verdict
  `agents/<wave>/verdicts/<task-id>.md` with the SHA and gate codes.
- Decides APPROVE/REJECT. Approve = acceptance; GitHub approve is not required.

## Designer (if needed)

- Owns UI/UX; decisions are justified and validated on the relevant platforms.
