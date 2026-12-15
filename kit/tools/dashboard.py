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
  dashboard.py --serve [--port PORT] [--metronome PATH | --json-file PATH]

Input precedence: --json-file > stdin (if non-empty) > auto CLI invocation.
An explicit --metronome skips stdin entirely. Empty stdin (cron/hooks/CI often
leaves it at /dev/null) falls back to the CLI instead of failing.
Exit codes: 0 - ok; 1 - error (CLI failed, bad JSON, unwritable output);
2 - usage error.

Output contract (mirrors `board --json`): at rc 0 stdout is pure HTML when no
`--out` is given, so `dashboard.py > dashboard.html` produces a valid file -
this is the documented exception to the "last line is next:" protocol (same
rationale as spec_cli §3.4). With `--out`, stdout is human-readable
(`WROTE <path>` + a final `next:` line).

Serve mode (`--serve`): a stdlib http.server bound to 127.0.0.1 only
(loopback, never exposed), `--port` defaults to 8765 (0 picks a free port).
Every request re-reads the snapshot source (--json-file or the CLI), so the
page is always fresh; stdin is never read in this mode. GET / renders the page,
HEAD / returns the same headers without a body, other paths and other methods
answer 404 / 405; a failed snapshot source answers 500 with the exact
plain-text reason (the same `error: ...` text the one-shot path prints) and no
traceback. stdout at startup: `SERVING <url>` + a final `next:` line.
Ctrl-C exits cleanly.
Exit codes: 0 - ok; 1 - error (CLI failed, bad JSON, unwritable output, bind
failed); 2 - usage error (--serve together with --out, --port without --serve).
"""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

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
    raise SourceError(message)


class SourceError(Exception):
    """A snapshot-source failure carrying its exact `error: ...` message.

    fail() raises it everywhere; main() catches it once for the one-shot
    paths (`error: ...` + rc 1), the serve source catches it per request
    (HTTP 500 with the reason), usage errors stay argparse SystemExit(2)."""


def _port_error(port: int) -> str | None:
    """Validation message for --port, or None when the value is sane."""
    if port < 0 or port > 65535:
        return "--port must be 0-65535"
    return None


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
    parser.add_argument("--serve", action="store_true",
                        help="serve the dashboard on http://127.0.0.1:<port> (fresh render per request)")
    parser.add_argument("--port", type=int, metavar="PORT", default=None,
                        help="TCP port for --serve (default: 8765; 0 picks a free port)")
    args = parser.parse_args(argv)
    if args.serve and args.out:
        parser.error("--serve and --out are mutually exclusive")
    if args.port is not None and not args.serve:
        parser.error("--port requires --serve")
    if args.serve:
        if args.port is None:
            args.port = 8765
        port_error = _port_error(args.port)
        if port_error:
            parser.error(port_error)
    return args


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


def _snapshot(args, *, allow_stdin: bool) -> dict:
    """Resolve the snapshot source once (render) or per request (serve).

    Raises SourceError (with the exact reason) on any source failure; usage
    errors are argparse SystemExit(2) and are not caught here."""
    return _snapshot_from(args, allow_stdin=allow_stdin)


def _snapshot_from(args, *, allow_stdin: bool) -> dict:
    """The actual source resolution: --json-file > --metronome > stdin/CLI."""
    if args.json_file:
        return _parse_json(_read_json_file(args.json_file), "json-file")
    if args.metronome:
        # Explicit --metronome: go straight to the CLI without touching stdin
        # (a held-open pipe must not hang the renderer).
        return _run_cli(args.metronome)
    if not allow_stdin:
        # Serve mode never reads stdin; without an explicit source it uses the CLI.
        return _run_cli(args.metronome)
    # Empty or absent stdin must fall back to the CLI: in non-interactive
    # environments (cron, hooks, CI) stdin is /dev/null, yet isatty may be
    # False there, so emptiness - not tty detection - decides the fallback.
    raw = sys.stdin.read() if _is_piped() else ""
    return _parse_json(raw, "stdin") if raw.strip() else _run_cli(args.metronome)


def main(argv=None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)

    if args.serve:
        try:
            return _serve(args)
        except SourceError:
            # fail() already printed `error: ...` (e.g. bind failure).
            return RC_ERROR

    try:
        snapshot = _snapshot(args, allow_stdin=True)
        _validate(snapshot)
    except SourceError:
        # fail() already printed `error: ...`; keep rc 1 (previous contract).
        return RC_ERROR
    _write_out(render(snapshot), args.out)
    return RC_OK


def _serve(args) -> int:
    """HTTPServer on 127.0.0.1 only; every request re-renders a fresh page."""
    source = _make_source(args)
    try:
        server = HTTPServer(("127.0.0.1", args.port), _make_handler(source))
    except OSError as exc:
        fail(f"cannot bind 127.0.0.1:{args.port}: {exc}")
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"SERVING {url}")
    print("next: open the dashboard in a browser, then stop the server with Ctrl-C")
    sys.stdout.flush()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return RC_OK


def _make_source(args):
    """Return a zero-arg callable producing a fresh validated snapshot, or None
    with the exact failure reason (the handler turns it into HTTP 500)."""
    def source():
        try:
            snapshot = _snapshot(args, allow_stdin=False)
            _validate(snapshot)
            return snapshot, None
        except SourceError as exc:
            # The exact `error: ...` reason, so the 500 body explains what
            # actually went wrong instead of a bare exit code.
            return None, str(exc)
    return source


def _make_handler(source):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self._handle(head=False)

        def do_HEAD(self):
            self._handle(head=True)

        def _handle(self, head):
            if self.path != "/":
                self._reply(404, "text/plain; charset=utf-8",
                            "not found: only / is served\n", head=head)
                return
            snapshot, reason = source()
            if snapshot is None:
                self._reply(500, "text/plain; charset=utf-8",
                            f"dashboard source failed: {reason}\n", head=head)
                return
            self._reply(200, "text/html; charset=utf-8", render(snapshot), head=head)

        def _method_not_allowed(self):
            self._reply(405, "text/plain; charset=utf-8",
                        "method not allowed: use GET or HEAD\n")

        do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _method_not_allowed

        def _reply(self, code, ctype, body, head=False):
            data = body.encode("utf-8")
            self.send_response(code)
            if code == 405:
                self.send_header("Allow", "GET, HEAD")
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if not head:
                self.wfile.write(data)

        def log_message(self, fmt, *log_args):  # keep stdout to the contract
            pass

    return Handler


if __name__ == "__main__":
    sys.exit(main())
