"""CE-*: claim.py end-to-end against a local bare remote."""

from __future__ import annotations

import json
import time

import pytest

from conftest import requires_sh

pytestmark = requires_sh


def _seed_main(repo, git_cmd, write_file):
    write_file(repo, "README.md", "main\n")
    git_cmd(repo, "add", "README.md")
    assert git_cmd(repo, "commit", "-m", "initial").returncode == 0
    assert git_cmd(repo, "push", "-u", "origin", "main").returncode == 0


def _remote_json(repo, git_cmd, task, ref="origin/claims"):
    res = git_cmd(repo, "show", f"{ref}:claims/{task}.json")
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)


@pytest.mark.stage0
def test_ce1_happy_path(bare_remote, git_cmd, write_file, run_claim):
    """CE-1 (§2, §3): init -> claim -> status -> heartbeat -> release -> list -> reap."""
    repo = bare_remote("ce1").clone("a")
    _seed_main(repo, git_cmd, write_file)
    assert run_claim(repo, ["init"]).returncode == 0

    status_before = git_cmd(repo, "status", "--porcelain").stdout
    assert status_before == ""

    claim = run_claim(repo, ["claim", "task1", "--owner", "A", "--branch-name",
                             "agent/A/task1"])
    assert claim.returncode == 0, claim.stderr
    assert "CLAIMED task1 by A" in claim.stdout

    status = run_claim(repo, ["status", "task1"])
    assert status.returncode == 0
    assert "task1: held owner=A" in status.stdout

    hb = run_claim(repo, ["heartbeat", "task1", "--owner", "A", "--progress", "half done"])
    assert hb.returncode == 0, hb.stderr
    assert "HEARTBEAT task1" in hb.stdout

    rel = run_claim(repo, ["release", "task1", "--owner", "A"])
    assert rel.returncode == 0, rel.stderr
    assert "RELEASED task1" in rel.stdout

    free = run_claim(repo, ["status", "task1"])
    assert "task1: free" in free.stdout

    listing = run_claim(repo, ["list"])
    assert listing.returncode == 0
    assert "registry: empty" in listing.stdout

    assert run_claim(repo, ["claim", "task2", "--owner", "A", "--ttl", "1"]).returncode == 0
    time.sleep(2)
    reap = run_claim(repo, ["reap", "--ttl", "1"])
    assert reap.returncode == 0, reap.stderr
    assert "reaped 1" in reap.stdout

    # CAS plumbing never touches the working tree
    assert git_cmd(repo, "status", "--porcelain").stdout == ""


@pytest.mark.stage0
def test_ce2_held_by_other(bare_remote, git_cmd, write_file, run_claim):
    """CE-2 (§2): claiming an occupied task returns HELD_BY_OTHER with rc=2."""
    remote = bare_remote("ce2")
    a, b = remote.clone_pair()
    _seed_main(a, git_cmd, write_file)
    assert run_claim(a, ["init"]).returncode == 0
    assert run_claim(a, ["claim", "task1", "--owner", "A"]).returncode == 0

    res = run_claim(b, ["claim", "task1", "--owner", "B"])
    assert res.returncode == 2
    assert "HELD_BY_OTHER task1 A" in res.stdout


@pytest.mark.stage0
def test_ce3_heartbeat_unpushed_branch_warns(bare_remote, git_cmd, write_file, run_claim):
    """CE-3 (§5.4): heartbeat of an unpushed branch warns and writes no head."""
    repo = bare_remote("ce3").clone("a")
    _seed_main(repo, git_cmd, write_file)
    assert run_claim(repo, ["init"]).returncode == 0
    assert run_claim(repo, ["claim", "task1", "--owner", "A"]).returncode == 0

    git_cmd(repo, "checkout", "-b", "agent/A/task1")
    write_file(repo, "work.txt", "wip\n")
    git_cmd(repo, "add", "work.txt")
    git_cmd(repo, "commit", "-m", "unpushed")

    res = run_claim(repo, ["heartbeat", "task1", "--owner", "A"])
    assert res.returncode == 0, res.stderr
    assert "not on the remote branch" in res.stderr or "WARNING" in res.stderr
    record = _remote_json(repo, git_cmd, "task1")
    assert record.get("head") in (None, "")


@pytest.mark.stage1
def test_ce4_push_failure_is_not_held(bare_remote, git_cmd, write_file, run_claim):
    """CE-4 (§5.4, §13/Ф0.8): a pre-receive refusal is ERROR, never 'occupied'."""
    remote = bare_remote("ce4")
    repo = remote.clone("a")
    _seed_main(repo, git_cmd, write_file)
    assert run_claim(repo, ["init"]).returncode == 0

    hook = remote.path / "hooks" / "pre-receive"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text("#!/bin/sh\necho 'protected branch hook declined' >&2\nexit 1\n",
                    encoding="utf-8", newline="\n")
    hook.chmod(0o755)

    res = run_claim(repo, ["claim", "task1", "--owner", "A"])
    assert res.returncode == 1, (res.returncode, res.stdout, res.stderr)
    assert "HELD_BY_OTHER" not in res.stdout
    assert "push failed" in res.stderr or "Ошибка push" in res.stderr


@pytest.mark.stage1
def test_ce5_takeover_carries_progress(bare_remote, git_cmd, write_file, run_claim):
    """CE-5 (§5.4, §13/Ф0.8): expired takeover and --force takeover carry progress."""
    remote = bare_remote("ce5")
    a, b = remote.clone_pair()
    _seed_main(a, git_cmd, write_file)
    assert run_claim(a, ["init"]).returncode == 0

    assert run_claim(a, ["claim", "task1", "--owner", "A", "--branch-name",
                         "agent/A/task1", "--ttl", "1"]).returncode == 0
    hb = run_claim(a, ["heartbeat", "task1", "--owner", "A", "--progress", "half done"])
    assert hb.returncode == 0, hb.stderr
    time.sleep(2)
    res = run_claim(b, ["takeover", "task1", "--owner", "B"])
    assert res.returncode == 0, res.stderr
    assert "TAKEN_OVER task1 from A" in res.stdout
    record = _remote_json(b, git_cmd, "task1")
    assert record["owner"] == "B"
    assert record["branch"] == "agent/B/task1"
    assert "A" in record["prev_owners"]
    assert record["progress"] == "half done"

    assert run_claim(a, ["claim", "task2", "--owner", "A", "--ttl", "1800"]).returncode == 0
    forced = run_claim(b, ["takeover", "task2", "--owner", "B", "--force"])
    assert forced.returncode == 0, forced.stderr
    assert "TAKEN_OVER task2 from A" in forced.stdout
