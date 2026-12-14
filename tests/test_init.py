"""INIT-*: `metronome init` device identity + PROJECT.md, and install integration."""

from __future__ import annotations

import re

import pytest

from conftest import read_text, requires_sh

pytestmark = requires_sh

# Generated ids are readable words: adjective-noun-NN.
ID_RE = re.compile(r"^[a-z]+-[a-z]+-[0-9]{2}$")
# The general id grammar accepted by valid_id: [A-Za-z0-9._-], start alnum.
ID_GRAMMAR = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _raw_install(run_sh, install_sh, repo, *extra):
    """Install the layout without init, so the test owns the init call."""
    res = run_sh(install_sh, ["install", ".", "--no-init", *extra], cwd=repo,
                 timeout=120)
    assert res.returncode == 0, res.stdout + res.stderr
    return res


def _device_field(repo, key):
    path = repo / ".metronome" / "config" / "device"
    for line in read_text(path).splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1]
    return None


def _project_template(repo):
    return read_text(repo / ".metronome" / "core" / "templates" / "PROJECT.md")


def _last_stdout_line(res):
    lines = [line for line in res.stdout.splitlines() if line.strip()]
    assert lines, "no stdout"
    return lines[-1]


@pytest.mark.stage0
def test_init1_install_reaches_ready_with_commit_suggestion(target_repo, run_sh,
                                                            install_sh):
    """INIT-1: a real install auto-runs init + doctor -> READY + commit suggestion."""
    repo = target_repo("init1")
    res = run_sh(install_sh, ["install", "."], cwd=repo, timeout=120)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "result: READY" in res.stdout
    assert 'git commit -m "chore: install metronome"' in res.stdout
    assert _last_stdout_line(res).startswith("next:")
    assert (repo / ".metronome" / "config" / "device").is_file()


@pytest.mark.stage0
def test_init2_install_no_init_skips_device(target_repo, run_sh, install_sh):
    """INIT-2: `install --no-init` leaves no device and points at init."""
    repo = target_repo("init2")
    res = run_sh(install_sh, ["install", ".", "--no-init"], cwd=repo, timeout=120)
    assert res.returncode == 0, res.stdout + res.stderr
    assert not (repo / ".metronome" / "config" / "device").exists()
    assert "init" in _last_stdout_line(res).lower()


@pytest.mark.stage0
def test_init3_generated_id_and_local_email(target_repo, run_sh, install_sh,
                                            run_metronome):
    """INIT-3: init generates a valid id, takes the local git email, doctor READY."""
    repo = target_repo("init3")
    _raw_install(run_sh, install_sh, repo)

    res = run_metronome(repo, ["init"])
    assert res.returncode == 0, res.stdout + res.stderr
    assert "result: READY" in res.stdout

    dev_id = _device_field(repo, "id")
    assert ID_RE.match(dev_id), dev_id
    assert ID_GRAMMAR.match(dev_id), dev_id
    assert _device_field(repo, "email") == "agent@example.com"


@pytest.mark.stage0
def test_init4_idempotent_second_init_keeps_id(target_repo, run_sh, install_sh,
                                               run_metronome):
    """INIT-4: a second init keeps the id and reports unchanged."""
    repo = target_repo("init4")
    _raw_install(run_sh, install_sh, repo)

    first = run_metronome(repo, ["init"])
    assert first.returncode == 0, first.stdout + first.stderr
    dev_id = _device_field(repo, "id")

    second = run_metronome(repo, ["init"])
    assert second.returncode == 0, second.stdout + second.stderr
    assert "unchanged" in second.stdout
    assert _device_field(repo, "id") == dev_id


@pytest.mark.stage1
def test_init5_invalid_id_and_force_change(target_repo, run_sh, install_sh,
                                           run_metronome):
    """INIT-5: invalid --id is rc64; changing an id needs --force."""
    repo = target_repo("init5")
    _raw_install(run_sh, install_sh, repo)

    bad = run_metronome(repo, ["init", "--id", "bad id"])
    assert bad.returncode == 64, (bad.returncode, bad.stdout, bad.stderr)
    assert "invalid id" in (bad.stdout + bad.stderr)

    good = run_metronome(repo, ["init", "--id", "agent-01x"])
    assert good.returncode == 0, good.stdout + good.stderr
    assert _device_field(repo, "id") == "agent-01x"

    kept = run_metronome(repo, ["init", "--id", "other-02"])
    assert kept.returncode == 0, kept.stdout + kept.stderr
    assert "kept" in kept.stdout
    assert _device_field(repo, "id") == "agent-01x"

    forced = run_metronome(repo, ["init", "--id", "other-02", "--force"])
    assert forced.returncode == 0, forced.stdout + forced.stderr
    assert _device_field(repo, "id") == "other-02"


@pytest.mark.stage1
def test_init6_email_fallback_global_then_empty(target_repo, run_sh, install_sh,
                                                run_metronome, git_cmd, run_cmd):
    """INIT-6: local -> global email fallback; empty email still leaves READY."""
    # Global email is used when the local value is unset.
    repo = target_repo("init6-global")
    _raw_install(run_sh, install_sh, repo)
    git_cmd(repo, "config", "--unset", "user.email")
    assert run_cmd(["git", "config", "--global", "user.email", "global@example.com"],
                   cwd=repo).returncode == 0

    res = run_metronome(repo, ["init"])
    assert res.returncode == 0, res.stdout + res.stderr
    assert _device_field(repo, "email") == "global@example.com"

    # No local and no global: email stays empty, doctor is still READY.
    repo2 = target_repo("init6-empty")
    _raw_install(run_sh, install_sh, repo2)
    git_cmd(repo2, "config", "--unset", "user.email")
    run_cmd(["git", "config", "--global", "--unset", "user.email"], cwd=repo2)

    res2 = run_metronome(repo2, ["init"])
    assert res2.returncode == 0, res2.stdout + res2.stderr
    assert "result: READY" in res2.stdout
    assert _device_field(repo2, "email") == ""


@pytest.mark.stage1
def test_init7_project_fill_keep_and_backup(target_repo, run_sh, install_sh,
                                            run_metronome, write_file):
    """INIT-7: fill only when template; keep a custom PROJECT.md; --project backs up."""
    repo = target_repo("init7")
    _raw_install(run_sh, install_sh, repo)
    template = _project_template(repo)
    project = repo / ".metronome" / "PROJECT.md"
    assert read_text(project) == template

    first = run_metronome(repo, ["init"])
    assert first.returncode == 0, first.stdout + first.stderr
    filled = read_text(project)
    assert "## Auto-filled by metronome init" in filled

    custom = "# My spec\n\nCUSTOM CONTENT\n"
    write_file(repo, ".metronome/PROJECT.md", custom)
    kept = run_metronome(repo, ["init"])
    assert kept.returncode == 0, kept.stdout + kept.stderr
    assert "kept" in kept.stdout
    assert read_text(project) == custom

    forced = run_metronome(repo, ["init", "--project"])
    assert forced.returncode == 0, forced.stdout + forced.stderr
    backup = repo / ".metronome" / "PROJECT.md.bak"
    assert backup.is_file(), "PROJECT.md.bak missing after --project"
    assert read_text(backup) == custom
    refilled = read_text(project)
    assert "CUSTOM CONTENT" in refilled
    assert "## Auto-filled by metronome init" in refilled

    # A second refill must replace the block, not stack a duplicate.
    again = run_metronome(repo, ["init", "--project"])
    assert again.returncode == 0, again.stdout + again.stderr
    assert read_text(project).count("## Auto-filled by metronome init") == 1


@pytest.mark.stage1
def test_init8_no_fill_then_fill(target_repo, run_sh, install_sh, run_metronome):
    """INIT-8: --no-fill leaves the template (doctor rc4); a later init fills and is READY."""
    repo = target_repo("init8")
    _raw_install(run_sh, install_sh, repo)
    template = _project_template(repo)
    project = repo / ".metronome" / "PROJECT.md"

    nofill = run_metronome(repo, ["init", "--no-fill"])
    assert nofill.returncode == 4, (nofill.returncode, nofill.stdout, nofill.stderr)
    assert "NOT_READY" in nofill.stdout
    assert read_text(project) == template

    filled = run_metronome(repo, ["init"])
    assert filled.returncode == 0, filled.stdout + filled.stderr
    assert "result: READY" in filled.stdout
    assert read_text(project) != template


@pytest.mark.stage3
def test_init9_full_registers_dev_id_once(target_repo, run_sh, install_sh,
                                          run_metronome):
    """INIT-9: in profile=full the id is appended to dev-ids.txt exactly once."""
    repo = target_repo("init9")
    _raw_install(run_sh, install_sh, repo, "profile=full")

    first = run_metronome(repo, ["init"])
    assert first.returncode == 0, first.stdout + first.stderr
    dev_id = _device_field(repo, "id")

    second = run_metronome(repo, ["init"])
    assert second.returncode == 0, second.stdout + second.stderr

    registry = repo / ".metronome" / "config" / "dev-ids.txt"
    assert registry.is_file()
    tokens = [line.split()[0] for line in read_text(registry).splitlines() if line.strip()]
    assert tokens.count(dev_id) == 1


@pytest.mark.stage5
def test_init10_second_device_cold_clone(bare_remote, git_cmd, run_sh, install_sh,
                                         run_metronome):
    """INIT-10: a cold clone inits to READY with a distinct id and preserved PROJECT.md."""
    remote = bare_remote("init10")

    a = remote.clone("a")
    installed = run_sh(install_sh, ["install", "."], cwd=a, timeout=120)
    assert installed.returncode == 0, installed.stdout + installed.stderr
    assert git_cmd(a, "add", "-A").returncode == 0
    commit = git_cmd(a, "commit", "-m", "install")
    assert commit.returncode == 0, commit.stderr
    assert git_cmd(a, "push", "-u", "origin", "main").returncode == 0
    a_id = _device_field(a, "id")

    b = remote.clone("b")
    assert not (b / ".metronome" / "config" / "device").exists()
    assert not (b / ".metronome" / "state").exists()
    assert git_cmd(b, "config", "--get", "core.hooksPath").stdout.strip() == ""
    project_before = (b / ".metronome" / "PROJECT.md").read_bytes()

    res = run_metronome(b, ["init"])
    assert res.returncode == 0, res.stdout + res.stderr
    assert "result: READY" in res.stdout
    b_id = _device_field(b, "id")
    assert ID_RE.match(b_id), b_id
    assert b_id != a_id
    assert (b / ".metronome" / "PROJECT.md").read_bytes() == project_before
    tracked = git_cmd(b, "ls-files", ".metronome/config/device").stdout.strip()
    assert tracked == "", f"config/device must not be tracked: {tracked!r}"


@pytest.mark.stage0
def test_init11_install_commit_creates_commit(target_repo, run_sh, install_sh,
                                              write_file, git_cmd):
    """INIT-11: `install --commit` commits the install and next suggests git push."""
    repo = target_repo("init11")
    write_file(repo, "README.md", "hello\n")
    assert git_cmd(repo, "add", "README.md").returncode == 0
    assert git_cmd(repo, "commit", "-m", "initial").returncode == 0

    res = run_sh(install_sh, ["install", ".", "--commit"], cwd=repo, timeout=120)
    assert res.returncode == 0, res.stdout + res.stderr

    subjects = git_cmd(repo, "log", "--format=%s").stdout.splitlines()
    assert "chore: install metronome" in subjects
    assert "git push" in _last_stdout_line(res)

    # The executable bit must be pinned in the index, or a POSIX clone of a
    # Windows commit gets a non-executable CLI and hooks (doctor would lie).
    staged = git_cmd(repo, "ls-files", "-s", ".metronome/metronome",
                     ".metronome/core/hooks/pre-push").stdout
    modes = {line.split()[-1]: line.split()[0] for line in staged.splitlines() if line.strip()}
    assert modes.get(".metronome/metronome") == "100755", staged
    assert modes.get(".metronome/core/hooks/pre-push") == "100755", staged
