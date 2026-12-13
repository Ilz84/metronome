<!-- metronome managed block. Do not edit by hand; update the core via the installed CLI or kit. -->

# AGENTS.md - agent router

**First hop:** run `.metronome/metronome start` and follow its output (`next:`); on
`NOT_READY` run `.metronome/metronome doctor` and do not start work until `READY`.

- Hard rules: `.metronome/core/CORE.md`; specifics (commands, gates, hot files):
  `.metronome/PROJECT.md`
<!-- metronome:profile-process -->
- Process protocol: task cards, waves, and advisory verdicts — see
  `.metronome/core/CORE.md` and `.metronome/PROJECT.md`.
<!-- /metronome:profile-process -->
- Never: `force-push`; delete protected branches; commit secrets or personal
  config; edit hot files unless you are the Orchestrator.
