#!/usr/bin/env python3
"""Render a static HTML dashboard from `metronome board --json`.

Machine contract (works/spec_cli.md §3.4/§5.2): the renderer never reads
state.json or task cards directly. Its only input is the snapshot produced by
`metronome board --json` (rc 0 => clean JSON with a `next` field; a failed rc
means the JSON is not guaranteed - check rc first). The renderer:

- runs `metronome board --json` in the current repo (or takes a snapshot via
  `--json-file PATH` or stdin),
- checks the return code, parses the JSON, and renders a self-contained
  static HTML page (inline CSS, no JS, no network, no processes),
- escapes every JSON-sourced string with html.escape (XSS-safe by design).

Stdlib only. Output language is English (CLI output is always en).

Usage:
  dashboard.py [--metronome PATH] [--json-file PATH] [--out PATH]

Input precedence: --json-file > stdin (if non-empty) > auto CLI invocation.
An explicit --metronome skips stdin entirely. Empty stdin (cron/hooks/CI often
leaves it at /dev/null) falls back to the CLI instead of failing.
Exit codes: 0 - ok; 1 - error (CLI failed, bad JSON, unwritable output).

Output contract (mirrors `board --json`): at rc 0 stdout is pure HTML when no
`--out` is given, so `dashboard.py > dashboard.html` produces a valid file -
this is the documented exception to the "last line is next:" protocol (same
rationale as spec_cli §3.4). With `--out`, stdout is human-readable
(`WROTE <path>` + a final `next:` line).
"""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys

RC_OK = 0
RC_ERROR = 1

STATES = ("approved", "rejected", "pending", "claimed", "open")
SUMMARY_KEYS = ("waves", "tasks", "verdicts", "approved", "rejected",
                "pending", "claimed", "open")

_CSS = """
:root { color-scheme: light dark; }
body { font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 60rem;
       padding: 0 1rem; line-height: 1.45; }
h1 { font-size: 1.4rem; } h2 { font-size: 1.1rem; margin-top: 1.5rem; }
.meta { color: #888; font-size: .9rem; }
table { border-collapse: collapse; width: 100%; margin-top: .5rem; }
th, td { border: 1px solid #8886; padding: .25rem .6rem; text-align: left; }
th { background: #8881; }
td.state-approved { color: #1a7f37; font-weight: 600; }
td.state-rejected { color: #cf222e; font-weight: 600; }
td.state-pending  { color: #9a6700; font-weight: 600; }
td.state-claimed  { color: #0969da; font-weight: 600; }
td.state-open     { color: #6e7781; }
.next { margin-top: 1.5rem; padding: .6rem .9rem; background: #0969da1a;
        border-left: 4px solid #0969da; }
code { background: #8881; padding: .1rem .3rem; border-radius: 3px; }
"""


def fail(message: str):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(RC_ERROR)


def _parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="dashboard.py",
        description="Render a static HTML dashboard from `metronome board --json`.",
    )
    parser.add_argument("--metronome", metavar="PATH",
                        help="path to the metronome CLI (default: .metronome/metronome)")
    parser.add_argument("--json-file", metavar="PATH",
                        help="read the board --json snapshot from PATH instead of the CLI")
    parser.add_argument("--out", metavar="PATH",
                        help="write HTML to PATH instead of stdout")
    return parser.parse_args(argv)


def _is_piped() -> bool:
    try:
        return not sys.stdin.isatty()
    except (ValueError, OSError):
        return False


def _read_json_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    except OSError as exc:
        fail(f"cannot read json-file {path}: {exc}")


def _parse_json(raw: str, source: str) -> dict:
    try:
        data = json.loads(raw)
    except (ValueError, TypeError) as exc:
        fail(f"{source} is not valid JSON: {exc}")
    if not isinstance(data, dict):
        fail(f"{source}: expected a JSON object")
    return data


def _run_cli(metronome: str | None) -> dict:
    """Run `metronome board --json`; rc must be 0 before the JSON is trusted."""
    cli = metronome or os.path.join(".metronome", "metronome")
    cmd = ["sh", cli, "board", "--json"] if os.name == "nt" else [cli, "board", "--json"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except OSError as exc:
        fail(f"cannot run {cli}: {exc}")
    except subprocess.TimeoutExpired:
        fail(f"{cli} board --json timed out")
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip().splitlines()
        fail(f"`{cli} board --json` exited with rc {proc.returncode}"
             + (f": {detail[-1]}" if detail else "; check rc before the JSON"))
    return _parse_json(proc.stdout, "CLI stdout")


def _validate(data: dict) -> None:
    """Validate the parts of the contract the renderer relies on."""
    for key in ("waves", "summary", "next"):
        if key not in data:
            fail(f"snapshot is missing the '{key}' field")
    if not isinstance(data["waves"], list):
        fail("'waves' must be a list")
    if not isinstance(data["summary"], dict):
        fail("'summary' must be an object")
    if not isinstance(data["next"], str):
        fail("'next' must be a string")
    for wave in data["waves"]:
        if not isinstance(wave, dict) or "wave" not in wave or "tasks" not in wave:
            fail("each wave needs 'wave' and 'tasks'")
        if not isinstance(wave["tasks"], list):
            fail("each wave's 'tasks' must be a list")
        for task in wave["tasks"]:
            if not isinstance(task, dict) or "id" not in task or "state" not in task:
                fail("each task needs 'id' and 'state'")
            if task["state"] not in STATES:
                fail(f"unknown task state: {task['state']!r}")


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def _task_row(task: dict) -> str:
    state = task["state"]
    claim = task.get("claim") or ""
    branch = task.get("branch") or ""
    claim_cell = ""
    if claim == "mine":
        claim_cell = f'<td>mine (<code>{esc(branch)}</code>)</td>' if branch else "<td>mine</td>"
    elif claim:
        # board --json puts the owner's dev-id here (e.g. "win-02") for other
        # devices' claims; "other" is never sent (kit/metronome claim_owner_for).
        claim_cell = (f"<td>{esc(claim)} (<code>{esc(branch)}</code>)</td>"
                      if branch else f"<td>{esc(claim)}</td>")
    else:
        claim_cell = "<td></td>"
    return (f"<tr><td>{esc(task['id'])}</td>"
            f'<td class="state-{esc(state)}">{esc(state)}</td>{claim_cell}</tr>')


def _wave_section(wave: dict) -> str:
    rows = "\n".join(_task_row(t) for t in wave["tasks"])
    return (f"<h2>{esc(wave['wave'])}</h2>\n"
            "<table><thead><tr><th>task</th><th>state</th><th>claim</th></tr></thead>\n"
            f"<tbody>\n{rows}\n</tbody></table>")


def render(snapshot: dict) -> str:
    """Render the validated snapshot as a self-contained HTML page."""
    summary = snapshot["summary"]
    chips = " ".join(
        f"<strong>{esc(key)}</strong>: {esc(summary.get(key, 0))}"
        for key in SUMMARY_KEYS
    )
    claims = ""
    if isinstance(snapshot.get("claims"), dict):
        c = snapshot["claims"]
        claims = (f'<p class="meta">claims cache: mine {esc(c.get("mine", 0))}, '
                  f"other {esc(c.get('other', 0))}, fetched <code>{esc(c.get('fetched', ''))}"
                  "</code></p>")
    waves = "\n".join(_wave_section(w) for w in snapshot["waves"])
    version = esc(snapshot.get("version", "?"))
    profile = esc(snapshot.get("profile", "?"))
    lang = esc(snapshot.get("lang", "?"))
    generated = esc(snapshot.get("generated_at", ""))
    stamp = f", generated {generated}" if generated else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>metronome dashboard ({version})</title>
<style>{_CSS}</style>
</head>
<body>
<h1>metronome dashboard</h1>
<p class="meta">version {version}, profile {profile}, lang {lang}{stamp}</p>
<p>{chips}</p>
{claims}
{waves}
<div class="next">next: {esc(snapshot['next'])}</div>
</body>
</html>
"""


def _write_out(text: str, out: str | None) -> None:
    if out:
        try:
            with open(out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        except OSError as exc:
            fail(f"cannot write {out}: {exc}")
        print(f"WROTE {out}")
        print("next: open the dashboard in a browser and follow its next action")
    else:
        # Pure HTML at rc 0: the documented machine-output exception, so that
        # `dashboard.py > dashboard.html` yields a valid file (cf. board --json).
        sys.stdout.write(text)


def main(argv=None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)

    if args.json_file:
        snapshot = _parse_json(_read_json_file(args.json_file), "json-file")
    elif args.metronome:
        # Explicit --metronome: go straight to the CLI without touching stdin
        # (a held-open pipe must not hang the renderer).
        snapshot = _run_cli(args.metronome)
    else:
        # Empty or absent stdin must fall back to the CLI: in non-interactive
        # environments (cron, hooks, CI) stdin is /dev/null, yet isatty may be
        # False there, so emptiness - not tty detection - decides the fallback.
        raw = sys.stdin.read() if _is_piped() else ""
        snapshot = _parse_json(raw, "stdin") if raw.strip() else _run_cli(args.metronome)

    _validate(snapshot)
    _write_out(render(snapshot), args.out)
    return RC_OK


if __name__ == "__main__":
    sys.exit(main())
