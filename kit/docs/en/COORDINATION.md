# COORDINATION.md - parallel agent work

> Installed with `profile=full`. `standard` and `lite` coordinate through cards and
> write zones only; this file and the registry are absent there.

A mechanism for coordinating several agents over one repository **across
devices**: a task is claimed by **exactly one** agent; progress is not lost on
handover; a crashed agent does not block the queue. The basis is a separate git
branch `claims` and an atomic claim through push (**compare-and-swap**, no brokers
and no `gh`).

Specifics (branch names, environment commands) are in `PROJECT.md`.

## 1. Model

- **Branch `claims`** is the single source of truth about who took what.
- A task = a file `claims/<task-id>.json` on that branch.
- Record schema:

  ```json
  {
    "task_id": "wave2-docs-bakeoff",
    "owner": "pc-01",
    "pc_id": "pc-01",
    "branch": "agent/pc-01/wave2-docs-bakeoff",
    "started_at": "2026-12-09T10:00:00Z",
    "heartbeat_at": "2026-12-09T10:05:00Z",
    "ttl_seconds": 1800,
    "head": "9f1c...40hex...",
    "head_branch": "agent/pc-01/wave2-docs-bakeoff",
    "progress": "short note on what was done",
    "prev_owners": ["pc-00"],
    "note": ""
  }
  ```

- `ttl_seconds` is the lease term. While `heartbeat_at` is fresher than `ttl`, the
  task is taken.
- `head` / `head_branch` are the **checkpoint**: the last recorded commit of the
  branch. This is exactly where the receiver continues.
- `prev_owners` is the history of task handover between agents.

**Heartbeat rule:** while you work, refresh the heartbeat **at least every `ttl/2`**
(~15 min at ttl 1800) and **push your branch**. Otherwise the lease expires, the
task is taken over, and one zone gets two writers - exactly what the mechanism
prevents.

## 2. Why this is atomic

Claiming a task is `git push origin claims`. If another agent moved the branch
between your read and push, git rejects the push (**non-fast-forward**) - exactly
one winner.

## 3. How to claim a task

### 3a. CLI (canonical)

The registry is a replaceable backend behind the CLI contract (`spec_cli`).
Claiming a task is one command; the owner identity comes from
`.metronome/config/device`:

```sh
metronome task take <task-id>
```

The CLI prints the result (`CLAIMED | TAKEN_OVER | HELD_BY_OTHER | CONTENDED`) and
a `next:` line - the ready next command. Other operations -
`metronome task heartbeat|release|list`. For a machine-readable overview of
waves, tasks and cached claims use `metronome board --json` (pure JSON; the next
action is its `next` field).

### 3b. Low-level path (reference)

If the CLI is unavailable, the same operation is performed by the stdlib helper
`.metronome/core/tools/claim.py` (claim/heartbeat/takeover/release; see §6) - the
CLI only wraps it. A manual git claim procedure (bare `git`, without the helper)
is not documented: the only supported path is the CLI/helper (the former manual
command contained the wrong `worktree` argument, rab §4.3).

### 3c. Multi-device walkthrough

Two devices share one remote; exactly one wins the claim. Device A creates and
takes the card; device B on the same remote gets a distinct return code (`2`) and
must pick another task - `task list`/`board` shows `owner=<A>`. When A's lease
expires, B's next `take` is a takeover that resumes from the recorded checkpoint:

```sh
# device A
metronome task new t1 --wave w1 --zone src/
git add agents/ && git commit -m "card t1" && git push origin main
metronome task take t1            # CLAIMED -> git checkout -B agent/<A>/t1 origin/main

# device B (same remote)
metronome task take t1            # HELD_BY_OTHER (rc 2) -> pick another task
metronome task list               # shows owner=<A>

# after the lease expires
metronome task take t1            # TAKEN_OVER -> continue from the checkpoint
```

## 4. Handover without losing progress

- While an agent works, it **regularly pushes its branch** and refreshes the
  heartbeat - so `head`/`progress` reflect the real checkpoint on the remote.
- An expired task can be **taken over**: the new claim **preserves** the
  predecessor's `prev_owners`, `head`, `progress`.
- An explicit handover is `takeover`: it carries over the history and prints
  RESUME instructions.

## 5. Hygiene

- **One writer per zone** is mandatory regardless of the registry (otherwise merge
  conflicts).
- Only the Orchestrator edits hot files (the list is in `PROJECT.md`).
- Do not touch other agents' `agent/*` branches (except `takeover`); after
  `release` delete the task branch - otherwise `head` in the registry points to a
  deleted branch and RESUME breaks.
- **Sync clocks (NTP):** expiry is a time comparison; a downward drift causes a
  false takeover of a live lease.
- The registry does not replace write zones. Multiple-account scenarios are out of
  scope for the kit (see README "Boundaries").

## 6. Helper `claim.py` (optional)

The registry backend is the stdlib helper `.metronome/core/tools/claim.py` (full
profile); the CLI `metronome task …` wraps it. Direct calls (service path):

```sh
# once: create the claims branch
python .metronome/core/tools/claim.py init
# claim a task
python .metronome/core/tools/claim.py claim <task-id> --owner <dev-id> \
    --branch-name agent/<dev-id>/<task-id>-<topic> --ttl 1800
# keep the lease and checkpoint
python .metronome/core/tools/claim.py heartbeat <task-id> --owner <dev-id> --progress "…"
# take over an expired one (preserving progress)
python .metronome/core/tools/claim.py takeover <task-id> --owner <dev-id>
# list / status / release
python .metronome/core/tools/claim.py list
python .metronome/core/tools/claim.py status <task-id>
python .metronome/core/tools/claim.py release <task-id> --owner <dev-id>
```

Return codes: `0` - success; `2` - `held_by_other` (taken, **do not claim**);
`3` - `contended` (a concurrent push won the race; retry later, this is **not**
"taken"); `1` - error (no git, invalid id, network/address - fix it, it is not
"taken").

Variables: `METRONOME_CLAIMS_REMOTE/BRANCH/DIR`,
`METRONOME_AGENT_NAME/METRONOME_AGENT_EMAIL` (identity of registry commits).
Registry record schema is §1; a separate seed file is not needed (the helper/CLI
creates the record).

## 7. Several tasks on one device

Two parallel tasks on one PC cannot run in one working tree - use `git worktree`
(one tree per task).

## 8. Merge serialization

Merge queue is unavailable to a personal repository (GitHub requires an owner
organization), so serialization is assembled without it:

1. **By construction:** task cards give tasks non-overlapping write zones, and
   claiming a task is atomic (§1-2) - "whoever claims first also merges"; parallel
   merges do not conflict by construction.
2. **Ritual:** merge one at a time, only after the task's gates are green and a
   verdict exists.
3. **Server enforcement (optional, owner's choice, outside the kit):** hosting
   branch rules - required status checks + linear history + block force-push; an
   owner bypass goes through a ruleset bypass.

This is discipline: the kit client does not enforce it (the breakdown is in README
"Mechanism and discipline").
