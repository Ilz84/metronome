"""BRD-*: read-only ``metronome board`` (+ the ``start`` board line).

The board needs only install+git, so it works right after ``install`` with no
device, hooks or network. Markers follow the file's CLI peers (stage2).
"""

from __future__ import annotations

import pytest

from conftest import requires_sh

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
    assert "0 open" in out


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

    start = run_metronome(repo, ["start"])
    assert start.returncode == 0, start.stderr
    board_lines = [ln for ln in start.stdout.splitlines() if ln.startswith("board:")]
    assert board_lines, start.stdout
    assert "task(s)" in board_lines[0]
