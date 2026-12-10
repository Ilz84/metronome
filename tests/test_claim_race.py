"""RCE-*: concurrent claim/init races (rab §2, §13/Ф4)."""

from __future__ import annotations

import subprocess

import pytest

from conftest import requires_sh

pytestmark = requires_sh


def _claim_py(git_cmd, repo, repo_src):
    from pathlib import Path

    root = Path(git_cmd(repo, "rev-parse", "--show-toplevel").stdout.strip())
    for rel in (".metronome/core/tools/claim.py", ".metronome/tools/claim.py"):
        candidate = root / rel
        if candidate.is_file():
            return candidate
    fallback = repo_src / "kit/tools/claim.py"
    if fallback.is_file():
        return fallback
    raise AssertionError("claim.py not found")


@pytest.mark.stage0
def test_rce1_claim_race_one_winner(bare_remote, git_cmd, write_file, run_claim,
                                    run_cmd, sandbox_env, repo_src):
    """RCE-1 (§2, §13/Ф4): concurrent claims yield exactly one CLAIMED, one HELD."""
    import sys

    remote = bare_remote("rce1")
    a, b = remote.clone_pair()
    write_file(a, "README.md", "main\n")
    git_cmd(a, "add", "README.md")
    git_cmd(a, "commit", "-m", "initial")
    git_cmd(a, "push", "-u", "origin", "main")
    assert run_claim(a, ["init"]).returncode == 0

    for index in range(3):
        task = f"task{index + 1}"
        claim_a = _claim_py(git_cmd, a, repo_src)
        claim_b = _claim_py(git_cmd, b, repo_src)
        procs = [
            subprocess.Popen([sys.executable, str(claim_a), "claim", task, "--owner", "agentA"],
                             cwd=str(a), env=sandbox_env, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE),
            subprocess.Popen([sys.executable, str(claim_b), "claim", task, "--owner", "agentB"],
                             cwd=str(b), env=sandbox_env, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE),
        ]
        results = [p.communicate(timeout=120) for p in procs]
        rcs = sorted(p.returncode for p in procs)
        out = results[0][0] + results[1][0]
        assert rcs == [0, 2], (task, rcs, results)
        assert out.count("CLAIMED") == 1, (task, out)
        assert out.count("HELD_BY_OTHER") == 1, (task, out)

    listing = run_claim(a, ["list"])
    assert listing.returncode == 0
    lines = [line for line in listing.stdout.splitlines() if line.startswith("- ")]
    assert len(lines) == 3, listing.stdout
    for line in lines:
        assert line.count("owner=") == 1


@pytest.mark.stage0
def test_rce2_init_race_one_branch(bare_remote, git_cmd, write_file, run_cmd, sandbox_env,
                                   repo_src):
    """RCE-2 (§2, §3): concurrent init from two clones both succeed, one branch."""
    import sys

    remote = bare_remote("rce2")
    a, b = remote.clone_pair()
    write_file(a, "README.md", "main\n")
    git_cmd(a, "add", "README.md")
    git_cmd(a, "commit", "-m", "initial")
    git_cmd(a, "push", "-u", "origin", "main")

    claim_a = _claim_py(git_cmd, a, repo_src)
    claim_b = _claim_py(git_cmd, b, repo_src)
    procs = [
        subprocess.Popen([sys.executable, str(claim_a), "init"], cwd=str(a),
                         env=sandbox_env, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE),
        subprocess.Popen([sys.executable, str(claim_b), "init"], cwd=str(b),
                         env=sandbox_env, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE),
    ]
    results = [p.communicate(timeout=120) for p in procs]
    assert [p.returncode for p in procs] == [0, 0], results
    refs = git_cmd(remote.path, "for-each-ref", "--format=%(refname)", "refs/heads/")
    branches = refs.stdout.split()
    assert branches.count("refs/heads/claims") == 1, branches
    assert "refs/heads/main" in branches, branches
