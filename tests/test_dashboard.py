"""DASH-*: the static HTML dashboard renderer (kit/tools/dashboard.py).

The renderer is an external consumer of the machine contract of
`metronome board --json` (spec_cli §3.4/§5.2): rc first, then JSON, then
render. Tests use a fixture snapshot (not state.json / task cards).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from conftest import read_text

DASHBOARD = Path(__file__).resolve().parent.parent / "kit" / "tools" / "dashboard.py"

FIXTURE = {
    "version": "0.2.2",
    "profile": "full",
    "lang": "en",
    "waves": [
        {"wave": "demo", "tasks": [
            {"id": "t1", "state": "approved", "claim": "", "branch": ""},
            {"id": "t2", "state": "open", "claim": "", "branch": ""},
        ]},
        {"wave": "router", "tasks": [
            {"id": "r1", "state": "claimed", "claim": "mine", "branch": "agent/win-main/r1"},
        ]},
        {"wave": "dashboard", "tasks": [
            # board --json fills "branch" only for "mine" claims (board_json):
            # another device's claim shows the dev-id without a branch.
            {"id": "d1", "state": "claimed", "claim": "win-02", "branch": ""},
        ]},
    ],
    "summary": {"waves": 3, "tasks": 4, "verdicts": 1, "approved": 1,
                "rejected": 0, "pending": 0, "claimed": 2, "open": 1},
    "claims": {"mine": 1, "other": 1, "fetched": "2026-12-13T10:00:00Z"},
    "next": "create a task card: metronome task new <task-id>",
}


def _run(py, args, input_text=None):
    return py(args, input_text)


@pytest.fixture
def py(run_cmd, tmp_path):
    """Run dashboard.py with the sandbox environment (run_cmd)."""
    def run(args, input_text=None):
        return run_cmd([sys.executable, str(DASHBOARD), *args], cwd=tmp_path,
                       input_text=input_text)
    return run


@pytest.mark.stage3
def test_dash1_renders_fixture_snapshot(py, tmp_path):
    """DASH-1: a valid snapshot renders a self-contained HTML page."""
    snap = tmp_path / "snap.json"
    snap.write_text(json.dumps(FIXTURE), encoding="utf-8", newline="\n")
    out = tmp_path / "dash.html"
    res = _run(py, ["--json-file", str(snap), "--out", str(out)])
    assert res.returncode == 0, res.stderr
    html_text = read_text(out)
    for needle in ("<!DOCTYPE html>", "metronome dashboard",
                   "demo", "router", "t1", "r1",
                   "approved", "claimed",
                   "<strong>waves</strong>: 3", "<strong>tasks</strong>: 4",
                   "<strong>verdicts</strong>: 1", "<strong>approved</strong>: 1",
                   "<strong>claimed</strong>: 2", "<strong>open</strong>: 1",
                   # the state-* CSS class is rendered per task; t2 (open) is
                   # the simplest witness that the class matches the state.
                   '<td class="state-open">open</td>',
                   # P1: board --json sends "mine" or the owner dev-id, never
                   # "other"; the dashboard must show who holds the claim.
                   "mine (<code>agent/win-main/r1</code>)",
                   # branch is a "mine"-only field (board_json): a foreign
                   # dev-id renders without one.
                   "win-02</td>",
                   "metronome task new &lt;task-id&gt;",
                   "claims cache: mine 1, other 1"):
        assert needle in html_text, f"missing {needle!r} in the rendered HTML"
    assert "WROTE" in res.stdout
    lines = [line for line in res.stdout.splitlines() if line.strip()]
    assert len(lines) == 2, f"expected WROTE + next only, got {lines!r}"
    assert lines[0] == f"WROTE {out}", f"unexpected WROTE line: {lines[0]!r}"
    assert lines[1].startswith("next: "), f"missing trailing next line: {lines[1]!r}"


@pytest.mark.stage2
def test_dash2_bad_input_fails_clean(py, tmp_path):
    """DASH-2: failed CLI (rc first), invalid JSON and missing fields fail with rc 1."""
    # The CLI branch is the heart of the rc contract (spec_cli §3.4/§5.2):
    # a shim that prints garbage and exits with rc 4 must fail cleanly.
    shim = tmp_path / "shim.sh"
    shim.write_text("#!/bin/sh\necho 'error: metronome: NOT_READY diagnostics'\nexit 4\n",
                    encoding="utf-8", newline="\n")
    shim.chmod(0o755)  # POSIX: _run_cli executes it directly (0644 = PermissionError)
    res = _run(py, ["--metronome", str(shim)])
    assert res.returncode == 1
    assert res.stdout == "", res.stdout
    assert "rc 4" in res.stderr, res.stderr
    assert "error:" in res.stderr

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not json", encoding="utf-8", newline="\n")
    res = _run(py, ["--json-file", str(bad_json)])
    assert res.returncode != 0
    assert "error:" in (res.stdout + res.stderr)

    missing_field = tmp_path / "missing.json"
    missing_field.write_text(json.dumps({"version": "0.2.2"}), encoding="utf-8",
                             newline="\n")
    res = _run(py, ["--json-file", str(missing_field)])
    assert res.returncode != 0
    assert "error:" in (res.stdout + res.stderr)
    assert "waves" in (res.stdout + res.stderr)

    bad_tasks = tmp_path / "bad-tasks.json"
    bad_tasks.write_text(json.dumps({**FIXTURE, "waves": [{"wave": "w", "tasks": 5}]}),
                         encoding="utf-8", newline="\n")
    res = _run(py, ["--json-file", str(bad_tasks)])
    assert res.returncode != 0
    assert "error:" in (res.stdout + res.stderr), "tasks must fail cleanly, no traceback"
    assert "tasks" in (res.stdout + res.stderr)
    assert "Traceback" not in (res.stdout + res.stderr)

    # Empty piped stdin (cron/hooks/CI: stdin at /dev/null) falls back to the
    # CLI instead of failing on "stdin is not valid JSON".
    res = _run(py, [], input_text="")
    assert res.returncode != 0, "no CLI in the sandbox cwd - the error differs"
    assert "stdin" not in res.stderr, res.stderr


@pytest.mark.stage2
def test_dash3_escapes_json_strings(py, tmp_path):
    """DASH-3: every JSON-sourced string is html-escaped (XSS-safe)."""
    hostile = json.loads(json.dumps(FIXTURE))
    hostile["waves"][1]["tasks"][0]["id"] = 'r1<script>alert(1)</script>'
    hostile["waves"][1]["wave"] = "<b>router</b>"
    hostile["next"] = 'merge: metronome merge <b id="x">'
    hostile["claims"]["fetched"] = '" onload="alert(1)'
    snap = tmp_path / "hostile.json"
    snap.write_text(json.dumps(hostile), encoding="utf-8", newline="\n")
    out = tmp_path / "dash.html"
    res = _run(py, ["--json-file", str(snap), "--out", str(out)])
    assert res.returncode == 0, res.stderr
    text = read_text(out)
    assert "r1&lt;script&gt;alert(1)&lt;/script&gt;" in text
    assert "&lt;b&gt;router&lt;/b&gt;" in text
    assert "metronome merge &lt;b id=&quot;x&quot;&gt;" in text
    assert "&amp;quot; onload=" not in text  # no double-escaping artifacts
    for raw in ("<script", 'onload="alert', '<b id="x">'):
        assert raw not in text, f"raw markup leaked: {raw!r}"


@pytest.mark.stage3
def test_dash4_installed_full_repo(target_repo, install, run_metronome, run_cmd,
                                   tmp_path):
    """DASH-4: in an installed full repo the renderer works against real board --json."""
    repo = target_repo("dash4")
    assert install(repo, "profile=full", "lang=en").returncode == 0
    dash = repo / ".metronome" / "core" / "tools" / "dashboard.py"
    assert dash.is_file(), "full install must ship core/tools/dashboard.py"

    res = run_metronome(repo, ["board", "--json"])
    assert res.returncode == 0, res.stdout + res.stderr
    snap = tmp_path / "snap.json"
    snap.write_text(res.stdout, encoding="utf-8", newline="\n")

    rendered = tmp_path / "dash.html"
    proc = run_cmd([sys.executable, str(dash), "--json-file", str(snap),
                    "--out", str(rendered)], cwd=repo)
    assert proc.returncode == 0, proc.stderr
    text = read_text(rendered)
    assert "<!DOCTYPE html>" in text
    assert "metronome dashboard" in text
    assert '<div class="next">next: ' in text, (
        "the real snapshot's next action must reach the page"
    )

    # The main path: the renderer invokes the installed CLI itself (no stdin,
    # like a cron/CI call with stdin at /dev/null).
    auto = run_cmd([sys.executable, str(dash)], cwd=repo, input_text="")
    assert auto.returncode == 0, auto.stdout + auto.stderr
    assert auto.stdout.lstrip().startswith("<!DOCTYPE html>")
    assert auto.stdout.rstrip().endswith("</html>")


@pytest.mark.stage3
def test_dash5_stdout_is_pure_html(py, tmp_path):
    """DASH-5: without --out, stdout is pure HTML (documented exception)."""
    snap = tmp_path / "snap.json"
    snap.write_text(json.dumps(FIXTURE), encoding="utf-8", newline="\n")
    res = _run(py, ["--json-file", str(snap)])
    assert res.returncode == 0, res.stderr
    out = res.stdout
    assert out.lstrip().startswith("<!DOCTYPE html>")
    assert out.rstrip().endswith("</html>")
    # The only "next:" occurrence is inside the .next div (rendered content),
    # not a trailing human-readable line after </html>.
    last = out.rstrip().splitlines()[-1].strip()
    assert last == "</html>", f"trailing non-HTML line after </html>: {last!r}"
    assert '<div class="next">next: ' in out
    assert "WROTE" not in out


def _serve_request(url: str, method: str = "GET", timeout: float = 10.0):
    """Raw HTTP request via http.client: 404/405/500 must come back as statuses,
    not as HTTPError exceptions raised by urllib's default handler."""
    import http.client
    from urllib.parse import urlsplit

    parts = urlsplit(url)
    conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=timeout)
    try:
        conn.request(method, parts.path or "/")
        resp = conn.getresponse()
        return resp.status, resp.read().decode("utf-8"), dict(resp.getheaders())
    finally:
        conn.close()


def _serve_get(url: str, timeout: float = 10.0):
    status, body, _ = _serve_request(url, "GET", timeout)
    return status, body


def _start_line_reader(proc) -> None:
    """Pump proc.stdout into a queue so reads can time out (Windows-safe)."""
    import queue
    import threading

    if hasattr(proc, "_line_queue"):
        return
    q = queue.Queue()

    def pump():
        try:
            while True:
                line = proc.stdout.readline()
                if line == "":
                    q.put(None)
                    return
                q.put(line)
        except Exception:
            q.put(None)

    proc._line_queue = q
    threading.Thread(target=pump, daemon=True).start()


def _readline(proc, timeout: float):
    """Read one stdout line with a timeout; '' on timeout, None on EOF."""
    import queue

    _start_line_reader(proc)
    try:
        return proc._line_queue.get(timeout=timeout)
    except queue.Empty:
        return ""


def _serve_start(python_exe: str, cwd: Path, args, env=None, hold_stdin: bool = False):
    """Start `--serve --port 0` in the background; return the Popen handle."""
    import subprocess as sp

    kwargs = {"stdin": sp.PIPE} if hold_stdin else {}
    return sp.Popen([python_exe, str(DASHBOARD), "--serve", "--port", "0", *args],
                    cwd=str(cwd), stdout=sp.PIPE, stderr=sp.DEVNULL, text=True,
                    encoding="utf-8", env=env, **kwargs)


def _stop(proc) -> None:
    proc.terminate()
    if proc.stdin is not None:
        try:
            proc.stdin.close()
        except OSError:
            pass
    proc.wait(timeout=10)


def _wait_serving(proc, timeout: float = 15.0) -> str:
    import time

    deadline = time.monotonic() + timeout
    last = ""
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AssertionError(f"no SERVING line within {timeout}s (last: {last!r})")
        line = _readline(proc, min(0.25, remaining))
        if line == "":
            if proc.poll() is not None:
                raise AssertionError(f"server died early (rc={proc.returncode})")
            continue
        if line is None:
            raise AssertionError(f"server died early (rc={proc.poll()})")
        last = line
        if line.startswith("SERVING "):
            return line.split()[1]


@pytest.mark.stage2
def test_dash6_serves_fresh_pages(tmp_path, sandbox_env):
    """DASH-6: --serve answers / with a fresh page, 404 elsewhere, 405 on
    unsupported methods, HEAD / without a body; stdin is never read; loopback
    only; stdout starts with SERVING + next:."""
    snap = tmp_path / "snap.json"
    snap.write_text(json.dumps(FIXTURE), encoding="utf-8", newline="\n")
    proc = _serve_start(sys.executable, tmp_path, ["--json-file", str(snap)],
                        env=sandbox_env, hold_stdin=True)
    try:
        url = _wait_serving(proc)
        assert url.startswith("http://127.0.0.1:"), "must bind loopback only"

        status, body, _ = _serve_request(url)
        assert status == 200
        assert body.lstrip().startswith("<!DOCTYPE html>")
        assert "<strong>waves</strong>: 3" in body
        assert ('<div class="next">next: create a task card: '
                'metronome task new &lt;task-id&gt;</div>') in body

        status_head, body_head, _ = _serve_request(url, "HEAD")
        assert status_head == 200
        assert body_head == ""

        status_post, body_post, headers_post = _serve_request(url, "POST")
        assert status_post == 405
        assert headers_post.get("Allow") == "GET, HEAD"
        assert "method not allowed" in body_post

        # Freshness: rewrite the snapshot, the next request must reflect it.
        stale = json.loads(json.dumps(FIXTURE))
        stale["waves"][0]["tasks"][0]["state"] = "open"
        snap.write_text(json.dumps(stale), encoding="utf-8", newline="\n")
        status, body2 = _serve_get(url)
        assert status == 200
        assert '<td class="state-open">open</td>' in body2, "must re-render per request"

        # Only / is served.
        status404, body404 = _serve_get(url.rstrip("/") + "/nope")
        assert status404 == 404
        assert "Traceback" not in body404
    finally:
        _stop(proc)
    # The stdout contract (SERVING + next:) is covered in DASH-6b, which reads
    # both startup lines of a short-lived instance.


@pytest.mark.stage2
def test_dash6b_serve_stdout_contract_and_usage(py, tmp_path, run_cmd, sandbox_env):
    """DASH-6b: --serve stdout = SERVING <url> + next:; --serve + --out = usage
    error; negative --port rejected; a broken source answers 500 with a reason;
    a bind failure is a clean rc 1 error (no traceback)."""
    # Broken source: 500 with a plain-text reason, no traceback.
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8", newline="\n")
    proc = _serve_start(sys.executable, tmp_path, ["--json-file", str(bad)],
                        env=sandbox_env)
    try:
        url = _wait_serving(proc)
        status, body = _serve_get(url)
        assert status == 500
        assert "dashboard source failed" in body
        # The 500 body carries the exact reason (P2-1, verdict s1), not a bare rc.
        assert "not valid JSON" in body
        assert "Traceback" not in body
    finally:
        _stop(proc)

    # Usage errors (no server started).
    snap = tmp_path / "snap.json"
    snap.write_text(json.dumps(FIXTURE), encoding="utf-8", newline="\n")
    res = _run(py, ["--serve", "--out", "x.html", "--json-file", str(snap)])
    assert res.returncode == 2
    assert "mutually exclusive" in (res.stdout + res.stderr)

    res = _run(py, ["--serve", "--port", "-1", "--json-file", str(snap)])
    assert res.returncode == 2
    assert "0-65535" in (res.stdout + res.stderr)

    # Port above 65535 must be a clean usage error, not an OverflowError
    # traceback from the socket layer (P2-2, verdict s1).
    res = _run(py, ["--serve", "--port", "70000", "--json-file", str(snap)])
    assert res.returncode == 2
    assert "0-65535" in (res.stdout + res.stderr)

    # --port is meaningless without --serve: usage error, not a silent no-op.
    res = _run(py, ["--port", "9999", "--json-file", str(snap)])
    assert res.returncode == 2
    assert "--port requires --serve" in (res.stdout + res.stderr)

    # Bind failure (occupied port) is a clean rc 1 error, no traceback.
    import socket

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        busy_port = sock.getsockname()[1]
        res = run_cmd([sys.executable, str(DASHBOARD), "--serve", "--port",
                       str(busy_port), "--json-file", str(snap)], cwd=tmp_path)
    finally:
        sock.close()
    assert res.returncode == 1, (res.returncode, res.stdout, res.stderr)
    assert "cannot bind" in (res.stdout + res.stderr), res.stdout + res.stderr
    assert "Traceback" not in (res.stdout + res.stderr), res.stdout + res.stderr

    # The stdout contract (SERVING + next:) is verified by reading the first
    # two lines of a real short-lived server bound to port 0.
    proc = _serve_start(sys.executable, tmp_path, ["--json-file", str(snap)],
                        env=sandbox_env)
    try:
        url = _wait_serving(proc)
        assert url.startswith("http://127.0.0.1:")
        first = _readline(proc, 10.0)
        assert isinstance(first, str) and first.startswith("next: "), (
            f"expected next: after SERVING, got {first!r}"
        )
    finally:
        _stop(proc)
