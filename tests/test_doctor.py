"""DR-*: doctor and cold-clone bootstrap (rab §6.5, §13/Ф3.1–3.3)."""

from __future__ import annotations

import pytest

from conftest import any_of, read_text, requires_sh

pytestmark = requires_sh


def _seed_device_repo(remote, git_cmd, install, write_file):
    repo = remote.clone("a")
    assert install(repo, "profile=full").returncode == 0
    write_file(repo, ".metronome/PROJECT.md", "# Project\n\nMY REAL SPEC\n")
    write_file(repo, ".metronome/config/device", "id=pc-a\nemail=pc-a@example.com\n")
    git_cmd(repo, "add", "-A")
    commit = git_cmd(repo, "commit", "-m", "install")
    assert commit.returncode == 0, commit.stderr
    assert git_cmd(repo, "push", "-u", "origin", "main").returncode == 0
    return repo


@pytest.mark.stage5
def test_dr1_cold_clone_not_green(bare_remote, git_cmd, install, write_file, run_metronome):
    """DR-1 (§6.5, §13/Ф3.1–3.2): a cold clone is diagnosed with actionable fixes."""
    remote = bare_remote("dr1")
    _seed_device_repo(remote, git_cmd, install, write_file)
    clone = remote.clone("b")

    res = run_metronome(clone, ["doctor"])
    out = res.stdout + res.stderr
    assert res.returncode != 0
    assert any_of(out, ["hooks", "хук"])
    assert any_of(out, ["device", "устройств", "dev-id"])
    assert "fix:" in out
    assert any_of(out, ["git config core.hooksPath", "hooksPath"])
    assert any_of(out, ["device.sample", "config/device"])


@pytest.mark.stage5
def test_dr2_following_fixes_turns_green(bare_remote, git_cmd, install, write_file, run_metronome):
    """DR-2 (§13/Ф3.3, T5.1): applying the printed fixes makes doctor green."""
    remote = bare_remote("dr2")
    _seed_device_repo(remote, git_cmd, install, write_file)
    clone = remote.clone("b")

    first = run_metronome(clone, ["doctor"])
    assert first.returncode != 0

    git_cmd(clone, "config", "core.hooksPath", ".metronome/core/hooks")
    write_file(clone, ".metronome/config/device", "id=pc-b\nemail=pc-b@example.com\n")

    second = run_metronome(clone, ["doctor"])
    assert second.returncode == 0, second.stdout + second.stderr
    assert any_of(second.stdout, ["READY", "result: ready"])
    assert read_text(clone / ".metronome/state/state.json")
