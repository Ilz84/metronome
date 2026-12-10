"""CMH-*: prepare-commit-msg attribution (rab §4.4)."""

from __future__ import annotations

import pytest

from conftest import read_text, requires_sh

pytestmark = requires_sh


def _hook(repo, git_cmd):
    res = git_cmd(repo, "config", "--get", "core.hooksPath")
    hp = res.stdout.strip()
    if not hp:
        return repo / ".git" / "hooks" / "prepare-commit-msg"
    path = repo / hp
    return path / "prepare-commit-msg"


def _run_hook(run_sh, repo, git_cmd, message, source="message"):
    hook = _hook(repo, git_cmd)
    assert hook.is_file(), f"prepare-commit-msg not installed at {hook}"
    msg = repo / "COMMIT_MSG"
    msg.write_text(message, encoding="utf-8", newline="\n")
    res = run_sh(hook, [str(msg), source], cwd=repo)
    return res, read_text(msg)


@pytest.mark.stage1
def test_cmh1_valid_trailer(target_repo, install, run_sh, git_cmd, write_file):
    """CMH-1 (§4.4, §13/Ф0.6): a real commit gets a valid Co-Authored-By trailer."""
    repo = target_repo("cmh1")
    assert install(repo).returncode == 0
    email = "123456+user@users.noreply.github.com"
    git_cmd(repo, "config", "metronome.devId", "pc-01")
    git_cmd(repo, "config", "metronome.email", email)

    write_file(repo, "file.txt", "one\n")
    git_cmd(repo, "add", "file.txt")
    commit = git_cmd(repo, "commit", "-m", "ordinary commit")
    assert commit.returncode == 0, commit.stderr
    body = git_cmd(repo, "log", "-1", "--format=%B").stdout
    assert f"Co-Authored-By: Agent <{email}>" in body


@pytest.mark.stage1
def test_cmh2_no_email_no_trailer(target_repo, install, run_sh, git_cmd, write_file):
    """CMH-2 (§4.4): no email -> no trailer (never a bare devId@noreply)."""
    repo = target_repo("cmh2")
    assert install(repo).returncode == 0
    git_cmd(repo, "config", "metronome.devId", "pc-02")
    write_file(repo, "file.txt", "one\n")
    git_cmd(repo, "add", "file.txt")
    commit = git_cmd(repo, "commit", "-m", "no email")
    assert commit.returncode == 0, commit.stderr
    body = git_cmd(repo, "log", "-1", "--format=%B").stdout
    assert "Co-Authored-By:" not in body
    assert "pc-02@users.noreply.github.com" not in body


@pytest.mark.stage1
def test_cmh3_squash_and_merge_sources_are_valid(target_repo, install, run_sh, git_cmd):
    """CMH-3 (§4.4, §13/Ф0.6): squash/merge sources yield a valid trailer or none."""
    repo = target_repo("cmh3")
    assert install(repo).returncode == 0
    email = "777+agent@users.noreply.github.com"
    git_cmd(repo, "config", "metronome.email", email)
    for source in ("squash", "merge"):
        res, message = _run_hook(run_sh, repo, git_cmd, "subject\n", source)
        assert res.returncode == 0, res.stderr
        for line in message.splitlines():
            if line.startswith("Co-Authored-By:"):
                assert email in line
                assert line == f"Co-Authored-By: Agent <{email}>"


@pytest.mark.stage0
def test_cmh4_hook_is_idempotent(target_repo, install, run_sh, git_cmd):
    """CMH-4 (§3): running the hook twice does not duplicate the trailer."""
    repo = target_repo("cmh4")
    assert install(repo).returncode == 0
    git_cmd(repo, "config", "metronome.email", "idempotent@example.com")
    res, message = _run_hook(run_sh, repo, git_cmd, "subject\n")
    assert res.returncode == 0
    res2, message2 = _run_hook(run_sh, repo, git_cmd, message)
    assert res2.returncode == 0
    assert message2.count("Co-Authored-By:") == 1


@pytest.mark.stage0
def test_cmh5_no_devid_hook_is_silent(target_repo, install, git_cmd, write_file):
    """CMH-5 (§3): without any identity config the commit stays clean."""
    repo = target_repo("cmh5")
    assert install(repo).returncode == 0
    write_file(repo, "file.txt", "one\n")
    git_cmd(repo, "add", "file.txt")
    commit = git_cmd(repo, "commit", "-m", "clean")
    assert commit.returncode == 0, commit.stderr
    body = git_cmd(repo, "log", "-1", "--format=%B").stdout
    assert "Co-Authored-By:" not in body
