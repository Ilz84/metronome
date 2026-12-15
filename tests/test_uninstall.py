"""UNI-*: simple uninstall of the project artifact and of the user-level tool.

Every global/dispatcher call is sandboxed through ``METRONOME_SHARE`` and
``METRONOME_BIN`` under the fixture ``HOME``; the real ``~/.local`` is never
touched. Scripts are always run as ``sh <script>`` (no exec bits on Windows).
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from conftest import read_text, requires_sh

pytestmark = requires_sh

BEGIN = "<!-- metronome:begin"


@pytest.fixture
def kit(install_sh) -> Path:
    """The pristine kit checkout copy (it carries install.sh + kit/)."""
    return install_sh.parent


def _home(sandbox_env) -> Path:
    return Path(sandbox_env["HOME"])


def genv(home: Path) -> dict:
    """Isolate the tool cache and dispatcher away from the real user dirs."""
    return {
        "METRONOME_SHARE": str(home / "share"),
        "METRONOME_BIN": str(home / "bin"),
    }


def _dispatcher(home: Path) -> Path:
    return home / "bin" / "metronome"


def _global(run_sh, kit: Path, home: Path):
    return run_sh(kit / "install.sh", ["--global"], cwd=kit, env=genv(home),
                  timeout=120)


def _dispatch(run_cmd, home: Path, args, cwd: Path, timeout=120, env=None):
    merged = genv(home)
    if env:
        merged.update({k: str(v) for k, v in env.items()})
    return run_cmd(["sh", str(_dispatcher(home)), *args], cwd=cwd, timeout=timeout,
                   env=merged)


def _last_line(res):
    lines = [line for line in res.stdout.splitlines() if line.strip()]
    assert lines, "no stdout"
    return lines[-1]


def _single_next(text: str):
    nexts = [line for line in text.splitlines() if line.startswith("next:")]
    assert len(nexts) == 1, text
    lines = [line for line in text.splitlines() if line.strip()]
    assert lines and lines[-1].startswith("next:"), text


def _assert_single_next(res):
    _single_next(res.stdout)


@pytest.mark.stage0
def test_uni1_project_uninstall_preserves_user_data(target_repo, install, run_cmd,
                                                    run_sh, sandbox_env, kit,
                                                    git_cmd, write_file):
    """UNI-1: `metronome uninstall` (non-TTY) removes the M-zone, keeps U/S."""
    home = _home(sandbox_env)
    repo = target_repo("uni1")
    assert install(repo, "profile=full").returncode == 0
    write_file(repo, ".metronome/PROJECT.md", "MY REAL PROJECT\n")
    write_file(repo, ".metronome/config/device", "id=agent-01\nemail=a@example.com\n")
    write_file(repo, ".metronome/state/state.json", "{}\n")
    write_file(repo, "agents/w1/tasks/t1.md", "# card\n")
    assert (repo / "AGENTS.md").is_file()
    assert BEGIN in read_text(repo / "AGENTS.md")
    assert git_cmd(repo, "config", "--get", "core.hooksPath").stdout.strip()
    assert _global(run_sh, kit, home).returncode == 0

    res = _dispatch(run_cmd, home, ["uninstall"], cwd=repo, timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr
    out = res.stdout + res.stderr
    assert "uninstalled" in out.lower(), out
    assert "already uninstalled" not in out.lower(), out
    assert "metronome: uninstalled from " in out, out
    kept = [line for line in res.stdout.splitlines() if line.strip().startswith("kept:")]
    assert len(kept) == 1, res.stdout
    for token in ("PROJECT.md", "config/", "state/", "agents/"):
        assert token in kept[0], kept[0]
    _assert_single_next(res)
    assert "git add -A" in res.stdout, res.stdout

    # M-zone is gone; hooksPath is restored; the managed block is gone.
    assert not (repo / ".metronome/core").exists()
    assert not (repo / ".metronome/docs").exists()
    assert not (repo / ".metronome/metronome").exists()
    assert not (repo / ".metronome/manifest.txt").exists()
    agents = repo / "AGENTS.md"
    if agents.exists():
        assert BEGIN not in read_text(agents)
    assert git_cmd(repo, "config", "--get", "core.hooksPath").stdout.strip() == ""

    # U/S and the task/verdict area survive.
    assert read_text(repo / ".metronome/PROJECT.md") == "MY REAL PROJECT\n"
    assert (repo / ".metronome/config/device").is_file()
    assert (repo / ".metronome/state/state.json").is_file()
    assert (repo / "agents/w1/tasks/t1.md").is_file()


@pytest.mark.stage0
def test_uni2_uninstall_is_idempotent(target_repo, install, run_cmd, run_sh,
                                      sandbox_env, kit, install_sh):
    """UNI-2: a repeat uninstall says `already uninstalled` and exits 0."""
    home = _home(sandbox_env)
    repo = target_repo("uni2")
    assert install(repo).returncode == 0
    assert _global(run_sh, kit, home).returncode == 0

    first = _dispatch(run_cmd, home, ["uninstall"], cwd=repo)
    assert first.returncode == 0, first.stdout + first.stderr
    _assert_single_next(first)
    second = _dispatch(run_cmd, home, ["uninstall"], cwd=repo)
    assert second.returncode == 0, second.stdout + second.stderr
    assert "already uninstalled" in (second.stdout + second.stderr)
    _assert_single_next(second)

    direct = run_sh(install_sh, ["uninstall", ".", "--yes"], cwd=repo)
    assert direct.returncode == 0, direct.stdout + direct.stderr
    assert "already uninstalled" in (direct.stdout + direct.stderr)
    _assert_single_next(direct)


@pytest.mark.stage0
def test_uni3_project_cli_delegates_to_kit_installer(target_repo, install,
                                                     run_sh, run_metronome,
                                                     sandbox_env, kit):
    """UNI-3: `.metronome/metronome uninstall` finds a kit (cache or env) or says NOT_READY."""
    home = _home(sandbox_env)
    repo = target_repo("uni3")
    assert install(repo).returncode == 0

    # No cached tool and no METRONOME_KIT_DIR -> honest NOT_READY, nothing removed.
    clean_env = {
        "METRONOME_KIT_DIR": "",
        "METRONOME_SHARE": str(home / ".local" / "share" / "metronome"),
        "METRONOME_BIN": str(home / ".local" / "bin"),
    }
    missing = run_metronome(repo, ["uninstall"], env=clean_env)
    assert missing.returncode == 4, (missing.returncode, missing.stdout, missing.stderr)
    assert "NOT_READY" in missing.stdout
    _assert_single_next(missing)
    assert (repo / ".metronome/manifest.txt").is_file()

    # With the user-level cache present the CLI delegates to the cached installer.
    assert _global(run_sh, kit, home).returncode == 0
    sub = repo / "nested" / "dir"
    sub.mkdir(parents=True)
    bad_target = run_metronome(repo, ["uninstall", str(sub)], env=genv(home))
    assert bad_target.returncode == 1, (bad_target.returncode, bad_target.stdout, bad_target.stderr)
    assert "not the git repository root" in (bad_target.stdout + bad_target.stderr)
    _assert_single_next(bad_target)
    assert (repo / ".metronome/manifest.txt").is_file()
    res = run_metronome(repo, ["uninstall"], env=genv(home))
    assert res.returncode == 0, res.stdout + res.stderr
    assert "uninstalled" in (res.stdout + res.stderr).lower()
    _assert_single_next(res)
    assert not (repo / ".metronome/manifest.txt").exists()

    # An explicit kit checkout via METRONOME_KIT_DIR works without a cached tool.
    repo2 = target_repo("uni3b")
    assert install(repo2).returncode == 0
    res2 = run_metronome(repo2, ["uninstall"],
                         env={"METRONOME_KIT_DIR": str(kit)})
    assert res2.returncode == 0, res2.stdout + res2.stderr
    _assert_single_next(res2)
    assert not (repo2 / ".metronome/manifest.txt").exists()


@pytest.mark.stage3
def test_uni4_selfuninstall_removes_only_tool(target_repo, install, run_cmd,
                                              run_sh, run_metronome, sandbox_env,
                                              kit):
    """UNI-4: `selfuninstall` removes dispatcher + cache, leaves project installs alone."""
    home = _home(sandbox_env)
    repo = target_repo("uni4")
    assert install(repo).returncode == 0
    assert _global(run_sh, kit, home).returncode == 0
    before = (repo / ".metronome/metronome").read_bytes()

    res = _dispatch(run_cmd, home, ["selfuninstall"], cwd=repo, timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr
    out = res.stdout + res.stderr
    assert "tool removed" in out
    assert "project installs" in out
    assert "PATH" in out
    assert "bootstrap.sh" in out
    _assert_single_next(res)
    assert not _dispatcher(home).exists()
    assert not (home / "share").exists()

    # The project artifact is self-contained and still works.
    assert (repo / ".metronome/metronome").read_bytes() == before
    ver = run_metronome(repo, ["--version"])
    assert ver.returncode == 0, ver.stdout + ver.stderr
    assert "metronome" in ver.stdout


@pytest.mark.stage3
def test_uni5_cli_selfuninstall_via_cache(target_repo, install, run_sh,
                                          run_metronome, sandbox_env, kit):
    """UNI-5: project CLI `selfuninstall` delegates to the cached installer."""
    home = _home(sandbox_env)
    repo = target_repo("uni5")
    assert install(repo).returncode == 0
    assert _global(run_sh, kit, home).returncode == 0

    res = run_metronome(repo, ["selfuninstall"], env=genv(home))
    assert res.returncode == 0, res.stdout + res.stderr
    assert "tool removed" in (res.stdout + res.stderr)
    _assert_single_next(res)
    assert not _dispatcher(home).exists()
    assert not (home / "share").exists()
    assert (repo / ".metronome/metronome").is_file()


@pytest.mark.stage3
def test_uni6_install_sh_global_uninstall_and_idempotent(run_sh, sandbox_env, kit):
    """UNI-6: `install.sh --global --uninstall` is the offline equivalent and idempotent."""
    home = _home(sandbox_env)
    assert _global(run_sh, kit, home).returncode == 0
    res = run_sh(kit / "install.sh", ["--global", "--uninstall"], cwd=kit,
                 env=genv(home), timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "tool removed" in (res.stdout + res.stderr)
    _assert_single_next(res)
    assert "removed:" in res.stdout
    assert not _dispatcher(home).exists()
    assert not (home / "share").exists()

    again = run_sh(kit / "install.sh", ["--global", "--uninstall"], cwd=kit,
                   env=genv(home), timeout=60)
    assert again.returncode == 0, again.stdout + again.stderr
    assert "already uninstalled" in (again.stdout + again.stderr)
    _assert_single_next(again)

    # A dangling dispatcher symlink is still a trace: remove it, do not claim
    # "already uninstalled".
    try:
        os.symlink(str(home / "nowhere"), _dispatcher(home))
    except (OSError, NotImplementedError):
        return
    dangling = run_sh(kit / "install.sh", ["--global", "--uninstall"], cwd=kit,
                      env=genv(home), timeout=60)
    assert dangling.returncode == 0, dangling.stdout + dangling.stderr
    assert "tool removed" in (dangling.stdout + dangling.stderr)
    assert not _dispatcher(home).exists()
    assert not _dispatcher(home).is_symlink()
    _assert_single_next(dangling)


@pytest.mark.stage3
def test_uni7_unsafe_env_paths_rejected(target_repo, install, run_cmd, run_sh,
                                        sandbox_env, kit):
    """UNI-7: empty/`/`/`$HOME`/METRONOME_BIN=/ are refused before any rm."""
    home = _home(sandbox_env)
    repo = target_repo("uni7")
    assert install(repo).returncode == 0
    assert _global(run_sh, kit, home).returncode == 0

    # Guard through the dispatcher.
    res = _dispatch(run_cmd, home, ["selfuninstall"], cwd=repo,
                    env={"METRONOME_SHARE": "/"})
    assert res.returncode == 1, (res.returncode, res.stdout, res.stderr)
    assert "refusing unsafe" in (res.stdout + res.stderr).lower()
    _assert_single_next(res)
    assert _dispatcher(home).is_file()
    assert (home / "share").is_dir()
    rel = _dispatch(run_cmd, home, ["selfuninstall"], cwd=repo,
                    env={"METRONOME_SHARE": "relative/dir"})
    assert rel.returncode == 1, (rel.returncode, rel.stdout, rel.stderr)
    assert "refusing unsafe" in (rel.stdout + rel.stderr).lower()
    _assert_single_next(rel)

    # Guard through install.sh directly: '/', HOME, binary dir '/', empty,
    # relative paths and any '..' component.
    # Git Bash rewrites HOME to its POSIX form inside sh, so take the value
    # the shell itself sees (that is what `METRONOME_SHARE=$HOME` passes).
    shell_home = run_cmd(["sh", "-c", 'printf "%s" "$HOME"'], cwd=repo).stdout.strip()
    assert shell_home, "could not read shell HOME"
    extra_home_forms = []
    if os.name == "nt" and len(shell_home) > 3 and shell_home[0] == "/" \
            and shell_home[1].isalpha() and shell_home[2] == "/":
        win_drive = f"{shell_home[1].upper()}:"
        extra_home_forms = [
            win_drive + shell_home[2:],
            win_drive + "\\" + shell_home[3:].replace("/", "\\"),
        ]
    for env_extra in (
        {"METRONOME_SHARE": "/"},
        {"METRONOME_SHARE": shell_home},
        {"METRONOME_SHARE": shell_home + "/"},
        *({"METRONOME_SHARE": form} for form in extra_home_forms),
        {"METRONOME_BIN": "/"},
        {"METRONOME_SHARE": ""},
        {"METRONOME_SHARE": "relative/dir"},
        {"METRONOME_SHARE": "../escape"},
        {"METRONOME_SHARE": shell_home + "/.."},
        {"METRONOME_SHARE": "C:\\"},
        {"METRONOME_SHARE": "C:/"},
    ):
        base = genv(home)
        base.update(env_extra)
        out = run_sh(kit / "install.sh", ["--global", "--uninstall", "--yes"],
                     cwd=kit, env=base, timeout=60)
        assert out.returncode == 1, (env_extra, out.returncode, out.stdout, out.stderr)
        assert "refusing unsafe" in (out.stdout + out.stderr).lower(), out.stdout + out.stderr
        _assert_single_next(out)
    for form in extra_home_forms:
        out = _dispatch(run_cmd, home, ["selfuninstall"], cwd=repo,
                        env={"METRONOME_SHARE": form})
        assert out.returncode == 1, (form, out.returncode, out.stdout, out.stderr)
        assert "refusing unsafe" in (out.stdout + out.stderr).lower(), out.stdout + out.stderr
        _assert_single_next(out)
    assert _dispatcher(home).is_file()
    assert (home / "share").is_dir()


@pytest.mark.stage3
def test_uni8_real_home_is_not_touched(run_cmd, run_sh, sandbox_env, kit):
    """UNI-8: sandboxed runs never change the real user's ~/.local metronome paths."""
    home = _home(sandbox_env)
    real_user = Path(os.path.expanduser("~"))
    real_bin = real_user / ".local" / "bin" / "metronome"
    real_share = real_user / ".local" / "share" / "metronome"

    def snapshot():
        return (
            real_bin.exists(),
            real_bin.stat().st_mtime_ns if real_bin.exists() else None,
            real_share.exists(),
            real_share.stat().st_mtime_ns if real_share.exists() else None,
        )

    before = snapshot()
    assert _global(run_sh, kit, home).returncode == 0
    res = _dispatch(run_cmd, home, ["selfuninstall"], cwd=kit)
    assert res.returncode == 0, res.stdout + res.stderr
    assert snapshot() == before


@pytest.mark.stage0
def test_uni9_cli_help_and_usage_errors(target_repo, install, run_metronome):
    """UNI-9: CLI help lists both commands; unknown options are rc 64."""
    repo = target_repo("uni9")
    assert install(repo).returncode == 0

    helptext = run_metronome(repo, ["--help"])
    assert helptext.returncode == 0, helptext.stdout + helptext.stderr
    assert "uninstall" in helptext.stdout
    assert "selfuninstall" in helptext.stdout

    for args in (["uninstall", "--bogus"], ["uninstall", "profile=full"],
                 ["selfuninstall", "--bogus"]):
        res = run_metronome(repo, args)
        assert res.returncode == 64, (args, res.returncode, res.stdout, res.stderr)
        _assert_single_next(res)


@pytest.mark.stage3
def test_uni10_dispatcher_args_and_outside_git(target_repo, install, run_cmd,
                                               run_sh, sandbox_env, kit, tmp_path):
    """UNI-10: dispatcher parses its own args (rc64), accepts `--yes target`, needs a repo."""
    home = _home(sandbox_env)
    repo = target_repo("uni10")
    assert install(repo).returncode == 0
    assert _global(run_sh, kit, home).returncode == 0

    for args in (["uninstall", "--bogus"], ["uninstall", "profile=full"],
                 ["selfuninstall", "--bogus"], ["selfuninstall", "extra"]):
        bad = _dispatch(run_cmd, home, args, cwd=repo)
        assert bad.returncode == 64, (args, bad.returncode, bad.stdout, bad.stderr)
        _assert_single_next(bad)

    no_target = _dispatch(run_cmd, home, ["uninstall", str(repo / "nope")], cwd=repo)
    assert no_target.returncode == 64, (no_target.returncode, no_target.stdout, no_target.stderr)
    _assert_single_next(no_target)

    outside = tmp_path / "uni10-outside"
    outside.mkdir()
    nogit = _dispatch(run_cmd, home, ["uninstall"], cwd=outside)
    assert nogit.returncode == 4, (nogit.returncode, nogit.stdout, nogit.stderr)
    assert "NOT_READY" in (nogit.stdout + nogit.stderr)
    _assert_single_next(nogit)

    # Flag before target works from another directory.
    second = target_repo("uni10b")
    assert install(second).returncode == 0
    res = _dispatch(run_cmd, home, ["uninstall", "--yes", str(second)], cwd=outside)
    assert res.returncode == 0, res.stdout + res.stderr
    _assert_single_next(res)
    assert not (second / ".metronome/manifest.txt").exists()


@pytest.mark.stage0
@pytest.mark.skipif(os.name == "nt", reason="pty-based TTY test runs on POSIX only")
def test_uni11_tty_abort_prints_single_next(target_repo, install, sandbox_env,
                                            kit, run_sh):
    """UNI-11: on a TTY, answering `n` aborts without removing and prints one `next:`."""
    import pty
    import select
    import subprocess
    import time

    home = _home(sandbox_env)
    repo = target_repo("uni11")
    assert install(repo).returncode == 0
    assert _global(run_sh, kit, home).returncode == 0

    env = dict(sandbox_env)
    env.update(genv(home))
    master, slave = pty.openpty()
    proc = subprocess.Popen(
        ["sh", str(_dispatcher(home)), "uninstall"], cwd=str(repo), env=env,
        stdin=slave, stdout=slave, stderr=slave, close_fds=True,
    )
    os.close(slave)
    buf = b""
    sent = False
    deadline = time.time() + 30
    try:
        while time.time() < deadline:
            r, _, _ = select.select([master], [], [], 0.2)
            if r:
                try:
                    chunk = os.read(master, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                buf += chunk
                if not sent and b"[y/N]" in buf:
                    os.write(master, b"n\n")
                    sent = True
            if proc.poll() is not None:
                break
        rc = proc.wait(timeout=10)
    finally:
        if proc.poll() is None:
            proc.kill()
        os.close(master)
    text = buf.decode("utf-8", "replace").replace("\r\n", "\n")
    assert sent, text
    assert rc == 0, (rc, text)
    assert "aborted" in text, text
    _single_next(text)
    assert (repo / ".metronome/manifest.txt").is_file(), "abort must change nothing"


@pytest.mark.stage0
def test_uni12_partial_install_without_manifest_cleans_up(target_repo, install,
                                                          run_sh, install_sh):
    """UNI-12: a partial install (manifest gone) is still cleaned up idempotently."""
    repo = target_repo("uni12")
    assert install(repo).returncode == 0
    (repo / ".metronome/manifest.txt").unlink()

    res = run_sh(install_sh, ["uninstall", "."], cwd=repo)
    assert res.returncode == 0, res.stdout + res.stderr
    _assert_single_next(res)
    assert "uninstalled" in res.stdout.lower()
    assert not (repo / ".metronome/core").exists()
    assert not (repo / ".metronome/docs").exists()
    assert not (repo / ".metronome/metronome").exists()
    agents = repo / "AGENTS.md"
    if agents.exists():
        assert BEGIN not in read_text(agents)
