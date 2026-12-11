"""BRD-*: read-only ``metronome board`` (+ the ``start`` board line).

The board needs only install+git, so it works right after ``install`` with no
device, hooks or network. Markers follow the file's CLI peers (stage2).
"""

from __future__ import annotations

import json

import pytest

from conftest import read_text, requires_sh

pytestmark = requires_sh


def _has_next_line(stdout: str) -> bool:
    return any(line.startswith("next:") for line in stdout.splitlines())


@pytest.mark.stage2
def test_board_empty_after_install(target_repo, install, run_metronome):
    """BRD-1: an empty repo still prints a summary and a next step."""
    repo = target_repo("board-empty")
    res = install(repo)
    assert res.returncode == 0, res.stderr

    board = run_metronome(repo, ["board"])
    assert board.returncode == 0, board.stderr
    assert "0 task(s)" in board.stdout
    assert _has_next_line(board.stdout)
    assert "task new" in board.stdout


@pytest.mark.stage2
def test_board_lists_open_tasks(target_repo, install, run_metronome):
    """BRD-2: each card is listed as [open] until it is reviewed or claimed."""
    repo = target_repo("board-open")
    assert install(repo).returncode == 0

    for tid in ("t1", "t2"):
        new = run_metronome(repo, ["task", "new", tid, "--wave", "w1", "--zone", "src/a"])
        assert new.returncode == 0, new.stderr

    board = run_metronome(repo, ["board"])
    assert board.returncode == 0, board.stderr
    out = board.stdout
    assert "w1/t1" in out
    assert "w1/t2" in out
    assert out.count("[open]") == 2
    assert "2 open" in out
    assert "verdicts:" not in out


@pytest.mark.stage2
def test_board_marks_reviewed(target_repo, install, run_metronome, write_file, git_cmd):
    """BRD-3: a verdict flips a task from [open] to [reviewed]."""
    repo = target_repo("board-reviewed")
    assert install(repo).returncode == 0
    write_file(repo, ".metronome/config/device", "id=dev-01\nemail=a@b\n")

    new = run_metronome(repo, ["task", "new", "t1", "--wave", "w1", "--zone", "src/a"])
    assert new.returncode == 0, new.stderr
    assert git_cmd(repo, "add", "-A").returncode == 0
    assert git_cmd(repo, "commit", "-m", "init").returncode == 0

    verdict = run_metronome(repo, ["verdict", "new", "t1", "--role", "oracle"])
    assert verdict.returncode == 0, verdict.stderr

    board = run_metronome(repo, ["board"])
    assert board.returncode == 0, board.stderr
    out = board.stdout
    assert "w1/t1" in out
    assert "[reviewed]" in out
    assert "1 verdict(s)" in out
    assert "verdicts: 0 approved, 0 rejected, 1 pending" in out
    assert "0 open" in out


@pytest.mark.stage2
def test_board_marks_verdict_decisions(target_repo, install, run_metronome, write_file,
                                       git_cmd):
    """BRD-5: decisions are [approved]/[rejected]; next follows the board state."""
    repo = target_repo("board-decisions")
    assert install(repo).returncode == 0
    write_file(repo, ".metronome/config/device", "id=dev-01\nemail=a@b\n")

    for tid in ("t1", "t2"):
        new = run_metronome(repo, ["task", "new", tid, "--wave", "w1", "--zone", "src/a"])
        assert new.returncode == 0, new.stderr
    assert git_cmd(repo, "add", "-A").returncode == 0
    assert git_cmd(repo, "commit", "-m", "init").returncode == 0

    for tid in ("t1", "t2"):
        verdict = run_metronome(repo, ["verdict", "new", tid, "--role", "oracle"])
        assert verdict.returncode == 0, verdict.stderr

    def write_decision(tid, decision):
        path = repo / "agents" / "w1" / "verdicts" / f"{tid}.md"
        text = read_text(path).replace("**APPROVE** | **REJECT**", decision)
        path.write_text(text, encoding="utf-8", newline="\n")

    # Unfilled template: still [reviewed], and next asks for a decision.
    board = run_metronome(repo, ["board"])
    assert board.returncode == 0, board.stderr
    assert board.stdout.count("[reviewed]") == 2
    assert "fill the verdict decision" in board.stdout

    # One rejected: [rejected], and next asks to resolve it, not to merge.
    write_decision("t2", "**REJECT** - not ready")
    board = run_metronome(repo, ["board"])
    assert "w1/t1  [reviewed]" in board.stdout
    assert "w1/t2  [rejected]" in board.stdout
    assert "resolve rejected findings" in board.stdout

    # One approved: [approved], and next points at merge.
    write_decision("t1", "**APPROVE** - ok")
    board = run_metronome(repo, ["board"])
    out = board.stdout
    assert "w1/t1  [approved]" in out
    assert "w1/t2  [rejected]" in out
    assert "[reviewed]" not in out
    assert "2 verdict(s)" in out
    assert "verdicts: 1 approved, 1 rejected, 0 pending" in out
    assert "0 open" in out
    next_lines = [ln for ln in out.splitlines() if ln.startswith("next:")]
    assert next_lines and "merge" in next_lines[-1]


@pytest.mark.stage2
def test_start_includes_board_line(target_repo, install, run_metronome, write_file, git_cmd):
    """BRD-4: ``start`` prints a board summary line when card(s) exist."""
    repo = target_repo("board-start")
    assert install(repo).returncode == 0
    write_file(repo, ".metronome/config/device", "id=dev-01\nemail=a@b\n")

    new = run_metronome(repo, ["task", "new", "t1", "--wave", "w1", "--zone", "src/a"])
    assert new.returncode == 0, new.stderr
    assert git_cmd(repo, "config", "core.hooksPath", ".metronome/core/hooks").returncode == 0
    write_file(repo, ".metronome/PROJECT.md", "# Project\n\nMY REAL SPEC\n")
    assert git_cmd(repo, "add", "-A").returncode == 0
    assert git_cmd(repo, "commit", "-m", "card").returncode == 0
    verdict = run_metronome(repo, ["verdict", "new", "t1", "--role", "oracle"])
    assert verdict.returncode == 0, verdict.stderr

    start = run_metronome(repo, ["start"])
    assert start.returncode == 0, start.stderr
    board_lines = [ln for ln in start.stdout.splitlines() if ln.startswith("board:")]
    assert board_lines, start.stdout
    assert "task(s)" in board_lines[0]
    assert "verdicts: 0 approved, 0 rejected, 1 pending" in start.stdout


def _json_board(repo, run_metronome):
    res = run_metronome(repo, ["board", "--json"])
    assert res.returncode == 0, res.stderr
    assert not _has_next_line(res.stdout), res.stdout
    return json.loads(res.stdout)


@pytest.mark.stage2
def test_board_json_empty(target_repo, install, run_metronome):
    """BRD-6: --json is a pure, parseable dashboard even with no cards."""
    repo = target_repo("board-json-empty")
    assert install(repo).returncode == 0

    data = _json_board(repo, run_metronome)
    assert data["version"]
    assert data["profile"] == "standard"
    assert data["waves"] == []
    assert data["summary"] == {
        "waves": 0, "tasks": 0, "verdicts": 0, "approved": 0,
        "rejected": 0, "pending": 0, "claimed": 0, "open": 0,
    }
    assert data["claims"] is None
    assert "task new" in data["next"]


@pytest.mark.stage2
def test_board_json_reports_all_states(bare_remote, git_cmd, install, write_file,
                                       run_metronome):
    """BRD-7: approved/rejected/pending/claimed/open + counts + claim details."""
    remote = bare_remote("board-json")
    repo = remote.clone("a")
    res = install(repo, "profile=full")
    assert res.returncode == 0, res.stderr
    write_file(repo, ".metronome/PROJECT.md", "# Project\n\nMY REAL SPEC\n")
    write_file(repo, ".metronome/config/device", "id=dev-01\nemail=a@b\n")

    tids = ("t1", "t2", "t3", "t4", "t5")
    for tid in tids:
        new = run_metronome(repo, ["task", "new", tid, "--wave", "w1", "--zone", "src/a"])
        assert new.returncode == 0, new.stderr
    assert git_cmd(repo, "add", "-A").returncode == 0
    assert git_cmd(repo, "commit", "-m", "cards").returncode == 0
    assert git_cmd(repo, "push", "-u", "origin", "main").returncode == 0

    for tid in ("t1", "t2", "t3"):
        verdict = run_metronome(repo, ["verdict", "new", tid, "--role", "oracle"])
        assert verdict.returncode == 0, verdict.stderr

    for tid, decision in (("t1", "**APPROVE** - ok"), ("t2", "**REJECT** - no")):
        path = repo / "agents" / "w1" / "verdicts" / f"{tid}.md"
        path.write_text(
            read_text(path).replace("**APPROVE** | **REJECT**", decision),
            encoding="utf-8", newline="\n",
        )

    take = run_metronome(repo, ["task", "take", "t4"])
    assert take.returncode == 0, take.stderr

    data = _json_board(repo, run_metronome)
    tasks = {t["id"]: t for wave in data["waves"] for t in wave["tasks"]}
    assert {tid: t["state"] for tid, t in tasks.items()} == {
        "t1": "approved", "t2": "rejected", "t3": "pending",
        "t4": "claimed", "t5": "open",
    }
    assert tasks["t4"]["claim"] == "mine"
    assert tasks["t4"]["branch"] == "agent/dev-01/t4"
    assert data["summary"] == {
        "waves": 1, "tasks": 5, "verdicts": 3, "approved": 1,
        "rejected": 1, "pending": 1, "claimed": 1, "open": 1,
    }
    assert data["claims"]["mine"] == 1
    assert data["claims"]["other"] == 0
    assert "take an open task" in data["next"]


@pytest.mark.stage2
def test_board_rejects_unknown_flag(target_repo, install, run_metronome):
    """BRD-8: board flags are explicit; an unknown flag is a usage error."""
    repo = target_repo("board-flag")
    assert install(repo).returncode == 0

    res = run_metronome(repo, ["board", "--xml"])
    assert res.returncode == 64
    assert "unknown argument" in res.stderr
