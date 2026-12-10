"""HKP-*: hooksPath activation, subdirectory guard, honest status (rab §4.5)."""

from __future__ import annotations

import shutil

import pytest

from conftest import any_of, requires_sh

pytestmark = requires_sh


def _hooks_value(git_cmd, repo):
    return git_cmd(repo, "config", "--get", "core.hooksPath").stdout.strip()


def _assert_live_hooks(repo, value):
    path = repo / value
    assert path.is_dir(), f"hooksPath must point to an existing dir: {value}"
    assert (path / "pre-push").is_file()
    assert (path / "prepare-commit-msg").is_file()


@pytest.mark.stage0
def test_hkp1_set_if_unset(target_repo, install, git_cmd):
    """HKP-1 (§2, §3): a free hooksPath is claimed; our value is left alone."""
    repo = target_repo("hkp1")
    assert _hooks_value(git_cmd, repo) == ""
    assert install(repo).returncode == 0
    ours = _hooks_value(git_cmd, repo)
    _assert_live_hooks(repo, ours)
    assert install(repo).returncode == 0
    assert _hooks_value(git_cmd, repo) == ours


@pytest.mark.stage0
def test_hkp2_foreign_hookspath_untouched(target_repo, install, git_cmd):
    """HKP-2 (§3): a foreign hooksPath is never overwritten; collisions are warned."""
    repo = target_repo("hkp2")
    git_cmd(repo, "config", "core.hooksPath", ".husky")
    (repo / ".husky").mkdir()
    res = install(repo)
    assert res.returncode == 0, res.stderr
    assert _hooks_value(git_cmd, repo) == ".husky"
    assert any_of(res.stdout + res.stderr, ["NOT active", "not active", "не актив", "husky"])


@pytest.mark.stage0
def test_hkp3_unset_only_if_ours(target_repo, install, run_sh, install_sh, git_cmd):
    """HKP-3 (§3): uninstall removes only our hooksPath and restores the previous one."""
    foreign = target_repo("hkp3-foreign")
    git_cmd(foreign, "config", "core.hooksPath", ".custom-hooks")
    assert install(foreign).returncode == 0
    assert run_sh(install_sh, ["uninstall", "."], cwd=foreign).returncode == 0
    assert _hooks_value(git_cmd, foreign) == ".custom-hooks"

    ours = target_repo("hkp3-ours")
    assert install(ours).returncode == 0
    assert _hooks_value(git_cmd, ours) != ""
    assert run_sh(install_sh, ["uninstall", "."], cwd=ours).returncode == 0
    assert _hooks_value(git_cmd, ours) == ""


@pytest.mark.stage1
def test_hkp4_subdirectory_refused(target_repo, run_sh, install_sh, git_cmd):
    """HKP-4 (§4.5, §13/Ф0.9): installing into a subdirectory is refused cleanly."""
    repo = target_repo("hkp4")
    sub = repo / "packages" / "app"
    sub.mkdir(parents=True)
    before = _hooks_value(git_cmd, repo)
    res = run_sh(install_sh, ["install", "."], cwd=sub)
    assert res.returncode != 0, "install into a subdirectory must be refused"
    assert not (sub / ".metronome").exists()
    assert _hooks_value(git_cmd, repo) == before
    assert any_of(res.stdout + res.stderr, ["root", "корень", "repository"])


@pytest.mark.stage1
def test_hkp5_status_does_not_lie_about_dead_hooks(target_repo, install, run_sh, install_sh,
                                                   git_cmd):
    """HKP-5 (§4.5, §13/Ф0.9): status does not claim 'ours' when the hooks dir is gone."""
    repo = target_repo("hkp5")
    assert install(repo).returncode == 0
    value = _hooks_value(git_cmd, repo)
    assert value
    shutil.rmtree(repo / value)
    res = run_sh(install_sh, ["status", "."], cwd=repo)
    out = res.stdout + res.stderr
    assert res.returncode == 0
    assert "(ours)" not in out and "(наш)" not in out
    assert any_of(out, ["dead", "inactive", "not active", "missing", "не актив"])
