"""PSH-*: pre-push history protection (rab §4.6)."""

from __future__ import annotations

import pytest

from conftest import requires_sh

pytestmark = requires_sh


def _prepare(remote, install, git_cmd, write_file, name="a"):
    repo = remote.clone(name)
    write_file(repo, "file.txt", "one\n")
    git_cmd(repo, "add", "file.txt")
    assert git_cmd(repo, "commit", "-m", "initial").returncode == 0
    assert git_cmd(repo, "push", "-u", "origin", "main").returncode == 0
    assert install(repo).returncode == 0
    return repo


@pytest.mark.stage0
def test_psh1_delete_protected_branch_blocked(bare_remote, install, git_cmd, write_file):
    """PSH-1 (§4.6): deleting a protected branch is blocked."""
    remote = bare_remote("psh1")
    repo = remote.clone("a")
    write_file(repo, "file.txt", "one\n")
    git_cmd(repo, "add", "file.txt")
    git_cmd(repo, "commit", "-m", "initial")
    git_cmd(repo, "push", "-u", "origin", "main")
    git_cmd(repo, "branch", "claims")
    assert git_cmd(repo, "push", "origin", "claims").returncode == 0
    assert install(repo, "profile=full").returncode == 0

    res = git_cmd(repo, "push", "origin", "--delete", "claims")
    assert res.returncode != 0
    assert "pre-push" in (res.stdout + res.stderr).lower()


@pytest.mark.stage0
def test_psh2_force_push_protected_blocked(bare_remote, install, git_cmd, write_file):
    """PSH-2 (§4.6): a non-fast-forward push into a protected branch is blocked."""
    remote = bare_remote("psh2")
    repo = _prepare(remote, install, git_cmd, write_file)
    write_file(repo, "file.txt", "two\n")
    git_cmd(repo, "add", "file.txt")
    git_cmd(repo, "commit", "-m", "second")
    assert git_cmd(repo, "push", "origin", "main").returncode == 0
    base = git_cmd(repo, "rev-parse", "HEAD~1").stdout.strip()
    git_cmd(repo, "reset", "--hard", base)
    write_file(repo, "file.txt", "divergent\n")
    git_cmd(repo, "add", "file.txt")
    git_cmd(repo, "commit", "-m", "divergent")

    res = git_cmd(repo, "push", "--force", "origin", "main")
    assert res.returncode != 0
    assert "pre-push" in (res.stdout + res.stderr).lower()


@pytest.mark.stage0
def test_psh3_fast_forward_push_allowed(bare_remote, install, git_cmd, write_file):
    """PSH-3 (§4.6, §6.3): a normal fast-forward push passes (honest 'soft' invariant)."""
    remote = bare_remote("psh3")
    repo = _prepare(remote, install, git_cmd, write_file)
    write_file(repo, "file.txt", "two\n")
    git_cmd(repo, "add", "file.txt")
    git_cmd(repo, "commit", "-m", "second")
    res = git_cmd(repo, "push", "origin", "main")
    assert res.returncode == 0, res.stderr


@pytest.mark.stage4
def test_psh5_verdict_gate_if_implemented(bare_remote, install, git_cmd, write_file):
    """PSH-5 (§6.1, §13/Ф2.3): only when T4.2 (verdict hook) is implemented.

    Without an APPROVE verdict a push to a protected branch is blocked; with one it
    passes. The verdict hook is optional, so the test is skipped when the install has
    no verdict-aware pre-push hook.
    """
    from conftest import read_text

    remote = bare_remote("psh5")
    repo = _prepare(remote, install, git_cmd, write_file)
    res = git_cmd(repo, "config", "--get", "core.hooksPath")
    hook = repo / res.stdout.strip() / "pre-push"
    if "APPROVE" not in read_text(hook):
        pytest.skip("T4.2 verdict hook is not implemented in this kit")

    write_file(repo, "file.txt", "two\n")
    git_cmd(repo, "add", "file.txt")
    git_cmd(repo, "commit", "-m", "second")
    blocked = git_cmd(repo, "push", "origin", "main")
    assert blocked.returncode != 0

    write_file(repo, "agents/w1/verdicts/psh5.md", "APPROVE\n")
    git_cmd(repo, "add", "agents/w1/verdicts/psh5.md")
    git_cmd(repo, "commit", "-m", "verdict")
    allowed = git_cmd(repo, "push", "origin", "main")
    assert allowed.returncode == 0, allowed.stderr


@pytest.mark.stage0
def test_psh4_creating_new_protected_branch_allowed(bare_remote, install, git_cmd, write_file):
    """PSH-4 (§4.6): creating a not-yet-existing protected branch passes (remote zero)."""
    remote = bare_remote("psh4")
    repo = _prepare(remote, install, git_cmd, write_file)
    git_cmd(repo, "checkout", "-b", "claims")
    write_file(repo, "claims.txt", "registry\n")
    git_cmd(repo, "add", "claims.txt")
    git_cmd(repo, "commit", "-m", "create claims")
    res = git_cmd(repo, "push", "origin", "claims")
    assert res.returncode == 0, res.stderr
