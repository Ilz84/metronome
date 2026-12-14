"""GLB-*: the global `metronome` tool (cache, dispatcher, selfupdate, bootstrap).

Every global/dispatcher call is sandboxed through ``METRONOME_SHARE`` and
``METRONOME_BIN`` under the fixture ``HOME``; the real ``~/.local`` is never
touched. Scripts are always run as ``sh <script>`` (no exec bits on Windows).
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from conftest import read_text, requires_sh

pytestmark = requires_sh


@pytest.fixture
def kit(repo_src, workspace_root, tmp_path) -> Path:
    """A pristine kit checkout that also carries ``bootstrap.sh``.

    ``repo_src`` is the shared sandbox copy, but its top-level allow-list in
    conftest predates ``bootstrap.sh``; add the real entry point to a local copy
    so the global cache, ``--from`` selfupdate and bootstrap tests exercise it.
    """
    dest = tmp_path / "kit-src"
    shutil.copytree(repo_src, dest)
    shutil.copy2(workspace_root / "bootstrap.sh", dest / "bootstrap.sh")
    return dest


def _home(sandbox_env) -> Path:
    """The sandbox HOME that all tool state must stay under."""
    return Path(sandbox_env["HOME"])


def genv(home: Path) -> dict:
    """Isolate the tool cache and dispatcher away from the real user dirs."""
    return {
        "METRONOME_SHARE": str(home / "share"),
        "METRONOME_BIN": str(home / "bin"),
    }


def _version(kit: Path) -> str:
    return read_text(kit / "VERSION").strip()


def _global(run_sh, kit: Path, home: Path):
    """Build the global tool from a kit checkout into the sandbox home."""
    return run_sh(kit / "install.sh", ["--global"], cwd=kit,
                  env=genv(home), timeout=120)


def _dispatcher(home: Path) -> Path:
    return home / "bin" / "metronome"


def _dispatch(run_cmd, home: Path, args, cwd: Path, timeout=120, env=None):
    merged = genv(home)
    if env:
        merged.update({k: str(v) for k, v in env.items()})
    return run_cmd(["sh", str(_dispatcher(home)), *args], cwd=cwd, timeout=timeout,
                   env=merged)


def _current(home: Path) -> str:
    return read_text(home / "share" / "current").strip()


@pytest.mark.stage0
def test_glb1_global_layout_and_path_hint(kit, run_sh, sandbox_env):
    """GLB-1: `--global` builds the cache+dispatcher, one PATH hint, pinned ref."""
    home = _home(sandbox_env)
    version = _version(kit)

    res = _global(run_sh, kit, home)
    assert res.returncode == 0, res.stdout + res.stderr

    share = home / "share"
    cached = share / "kit" / version
    assert _current(home) == version, _current(home)
    assert (cached / "install.sh").is_file(), "cached install.sh missing"
    assert (cached / "VERSION").is_file(), "cached VERSION missing"
    assert (cached / "kit").is_dir(), "cached kit/ missing"
    assert (cached / "bootstrap.sh").is_file(), "cached bootstrap.sh missing"
    assert _dispatcher(home).is_file(), "dispatcher missing"

    # Exactly one shell-profile hint, and only because the bin dir is not on PATH.
    hints = [line for line in res.stdout.splitlines() if "export PATH" in line]
    assert len(hints) == 1, res.stdout

    # The bootstrap entry point pins the same release as VERSION.
    match = re.search(r"^DEFAULT_REF=(\S+)$", read_text(kit / "bootstrap.sh"),
                      re.MULTILINE)
    assert match, "DEFAULT_REF not found in bootstrap.sh"
    assert match.group(1) == f"v{version}", match.group(1)


@pytest.mark.stage0
def test_glb2_dispatcher_install_target(target_repo, run_cmd, run_sh, sandbox_env,
                                        kit):
    """GLB-2: `metronome install <target>` reaches READY and writes the device id."""
    home = _home(sandbox_env)
    assert _global(run_sh, kit, home).returncode == 0
    repo = target_repo("glb2")

    res = _dispatch(run_cmd, home, ["install", str(repo)], cwd=repo)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "result: READY" in res.stdout
    assert (repo / ".metronome" / "config" / "device").is_file()


@pytest.mark.stage0
def test_glb3_dispatcher_forwards_project_commands(target_repo, run_cmd, run_sh,
                                                   sandbox_env, kit):
    """GLB-3: inside a project `doctor` and `board` are forwarded to the CLI."""
    home = _home(sandbox_env)
    assert _global(run_sh, kit, home).returncode == 0
    repo = target_repo("glb3")
    installed = _dispatch(run_cmd, home, ["install", str(repo)], cwd=repo)
    assert installed.returncode == 0, installed.stdout + installed.stderr

    doctor = _dispatch(run_cmd, home, ["doctor"], cwd=repo)
    assert doctor.returncode == 0, doctor.stdout + doctor.stderr
    assert "result: READY" in doctor.stdout

    board = _dispatch(run_cmd, home, ["board"], cwd=repo)
    assert board.returncode == 0, board.stdout + board.stderr
    assert "0 task(s)" in board.stdout


@pytest.mark.stage0
def test_glb4_dispatcher_outside_project(target_repo, run_cmd, run_sh, sandbox_env,
                                         kit, tmp_path):
    """GLB-4: tool version, rc64 for unknown commands, and tool-level update."""
    home = _home(sandbox_env)
    assert _global(run_sh, kit, home).returncode == 0
    version = _version(kit)
    outside = tmp_path / "outside"
    outside.mkdir()

    ver = _dispatch(run_cmd, home, ["version"], cwd=outside)
    assert ver.returncode == 0, ver.stdout + ver.stderr
    assert f"tool: {version}" in ver.stdout

    unknown = _dispatch(run_cmd, home, ["nonsense"], cwd=outside)
    assert unknown.returncode == 64, (unknown.returncode, unknown.stdout, unknown.stderr)
    assert "next:" in unknown.stdout

    fresh = target_repo("glb4")
    updated = _dispatch(run_cmd, home, ["update"], cwd=fresh)
    assert updated.returncode == 0, updated.stdout + updated.stderr
    assert (fresh / ".metronome" / "manifest.txt").is_file(), "update was a no-op success"


@pytest.mark.stage3
def test_glb5_selfupdate_from_kit(run_cmd, run_sh, sandbox_env, kit, tmp_path):
    """GLB-5: `selfupdate --from <kit>` reinstalls the same version idempotently."""
    home = _home(sandbox_env)
    assert _global(run_sh, kit, home).returncode == 0
    before = _current(home)
    outside = tmp_path / "outside"
    outside.mkdir()

    res = _dispatch(run_cmd, home, ["selfupdate", "--from", str(kit)], cwd=outside)
    assert res.returncode == 0, res.stdout + res.stderr
    assert _current(home) == before, _current(home)


@pytest.mark.stage3
def test_glb6_global_install_is_idempotent(run_sh, sandbox_env, kit):
    """GLB-6: a second `--global` leaves no .old/.tmp cache dirs."""
    home = _home(sandbox_env)
    version = _version(kit)

    assert _global(run_sh, kit, home).returncode == 0
    second = _global(run_sh, kit, home)
    assert second.returncode == 0, second.stdout + second.stderr

    names = [entry.name for entry in (home / "share" / "kit").iterdir()]
    assert not [n for n in names if ".old" in n or ".tmp" in n], names
    assert _current(home) == version, _current(home)


@pytest.mark.stage3
def test_glb7_incomplete_kit_and_non_git_bootstrap(run_sh, sandbox_env, kit,
                                                   tmp_path):
    """GLB-7: lone install.sh needs bootstrap.sh; project mode needs a git repo."""
    home = _home(sandbox_env)

    lone = tmp_path / "lone"
    lone.mkdir()
    shutil.copy2(kit / "install.sh", lone / "install.sh")
    res = run_sh(lone / "install.sh", ["--global"], cwd=lone, env=genv(home))
    assert res.returncode == 1, (res.returncode, res.stdout, res.stderr)
    assert "bootstrap.sh" in (res.stdout + res.stderr), res.stdout + res.stderr

    nogit = tmp_path / "nogit"
    nogit.mkdir()
    res2 = run_sh(kit / "bootstrap.sh", ["--from", str(kit)], cwd=nogit,
                  env=genv(home))
    assert res2.returncode == 1, (res2.returncode, res2.stdout, res2.stderr)
    assert "git repository" in (res2.stdout + res2.stderr), res2.stdout + res2.stderr


@pytest.mark.stage3
def test_glb8_selfupdate_check_and_invalid_ref(run_cmd, run_sh, sandbox_env,
                                               kit, tmp_path):
    """GLB-8: `selfupdate --check` picks the numerically latest tag; bogus ref dies."""
    home = _home(sandbox_env)
    assert _global(run_sh, kit, home).returncode == 0
    outside = tmp_path / "outside"
    outside.mkdir()

    tags = tmp_path / "tags.txt"
    tags.write_text("refs/tags/v0.9.0\nrefs/tags/v0.10.0\nrefs/tags/v0.2.3\n",
                    encoding="utf-8")

    check = _dispatch(run_cmd, home, ["selfupdate", "--check"], cwd=outside,
                      env={"METRONOME_TAGS_FILE": tags})
    assert check.returncode == 0, check.stdout + check.stderr
    chosen = [line for line in check.stdout.splitlines()
              if re.match(r"^v[0-9]", line)]
    assert chosen == ["v0.10.0"], check.stdout
    assert "v0.9.0" not in check.stdout and "v0.2.3" not in check.stdout, check.stdout

    bad = run_sh(kit / "bootstrap.sh", ["--ref", "bogus"], cwd=outside,
                 env=genv(home))
    assert bad.returncode == 1, (bad.returncode, bad.stdout, bad.stderr)
    assert "invalid --ref" in (bad.stdout + bad.stderr), bad.stdout + bad.stderr


@pytest.mark.stage5
def test_glb9_bootstrap_from_kit_in_project(target_repo, run_sh, sandbox_env, kit):
    """GLB-9: `bootstrap.sh --from <kit>` installs the artifact offline -> READY."""
    home = _home(sandbox_env)
    repo = target_repo("glb9")

    res = run_sh(kit / "bootstrap.sh", ["--from", str(kit)], cwd=repo,
                 env=genv(home))
    assert res.returncode == 0, res.stdout + res.stderr
    assert "result: READY" in res.stdout


@pytest.mark.stage5
def test_glb10_bootstrap_global_from_non_git(run_sh, sandbox_env, kit, tmp_path):
    """GLB-10: `bootstrap.sh --global --from <kit>` needs no git repo."""
    home = _home(sandbox_env)
    nogit = tmp_path / "nogit-global"
    nogit.mkdir()

    res = run_sh(kit / "bootstrap.sh", ["--global", "--from", str(kit)],
                 cwd=nogit, env=genv(home))
    assert res.returncode == 0, res.stdout + res.stderr
    assert _current(home) == _version(kit)
    assert _dispatcher(home).is_file()


@pytest.mark.stage5
def test_glb11_dispatcher_flag_first_from_subdir(target_repo, run_cmd, run_sh,
                                                 sandbox_env, kit):
    """GLB-11: `install --dry-run` from a subdirectory resolves the repo root."""
    home = _home(sandbox_env)
    assert _global(run_sh, kit, home).returncode == 0
    repo = target_repo("glb11")
    sub = repo / "nested" / "dir"
    sub.mkdir(parents=True)

    res = _dispatch(run_cmd, home, ["install", "--dry-run"], cwd=sub)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "not the git repository root" not in (res.stdout + res.stderr)
    assert "dry-run" in res.stdout
