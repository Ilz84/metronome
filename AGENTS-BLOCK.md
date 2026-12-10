<!-- metronome managed block. Do not edit by hand; update the core via the installed CLI or kit. -->

# AGENTS.md - agent router

**First hop:** run `.metronome/metronome start` and follow its output. It prints the
current state and the next command (`next:`); read docs only as it points you.

- If `.metronome/metronome start` returns `NOT_READY`, run `.metronome/metronome doctor`,
  clear the blockers, and do not start work until `READY`.

- Hard rules: `.metronome/core/CORE.md`
- Project specifics (commands, gates, hot files): `.metronome/PROJECT.md`
- Never: `force-push`; delete protected branches; commit secrets or personal config;
  edit hot files unless you are the Orchestrator.
