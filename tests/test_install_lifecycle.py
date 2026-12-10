"""LIF-*: installer lifecycle, update ownership and residual honesty."""

from __future__ import annotations

import re

import pytest

from conftest import any_of, read_text, requires_sh

pytestmark = requires_sh

BEGIN = "<!-- metronome:begin"
END = "<!-- metronome:end -->"


def _version(repo):
    return read_text(repo / ".metronome" / "manifest.txt").split("version=", 1)[1].splitlines()[0]


def _count(text, token):
    return text.count(token)


@pytest.mark.stage0
def test_lif1_install_status_uninstall_clean(tmp_path, target_repo, install, run_sh, install_sh,
                                            git_cmd):
    """LIF-1 (§2, §3, §13/Ф4): install -> status -> uninstall leaves no installer traces."""
    repo = target_repo("lifecycle")
    res = install(repo)
    assert res.returncode == 0, res.stderr
    agents = read_text(repo / "AGENTS.md")
    assert _count(agents, BEGIN) == 1 and _count(agents, END) == 1
    assert (repo / ".metronome" / "manifest.txt").is_file()

    hp = git_cmd(repo, "config", "--get", "core.hooksPath").stdout.strip()
    assert hp, "hooksPath must be configured by install"
    assert (repo / hp / "pre-push").is_file()

    ver = _version(repo)
    status = run_sh(install_sh, ["status", "."], cwd=repo)
    assert status.returncode == 0
    assert any_of(status.stdout, ["installed: yes", "установлен: да"])
    assert ver in status.stdout
    assert any_of(status.stdout, ["present", "есть"])

    # injected mode: user content before/after the block survives
    agents_path = repo / "AGENTS.md"
    agents_path.write_text(
        "# USER HEAD\n\n" + agents + "\n# USER TAIL\n", encoding="utf-8", newline="\n"
    )
    upd = install(repo)
    assert upd.returncode == 0, upd.stderr
    assert "# USER HEAD" in read_text(agents_path) and "# USER TAIL" in read_text(agents_path)

    un = run_sh(install_sh, ["uninstall", "."], cwd=repo)
    assert un.returncode == 0, un.stderr
    final = read_text(agents_path) if agents_path.exists() else ""
    assert BEGIN not in final and END not in final
    assert not (repo / ".metronome" / "core").exists()
    assert not (repo / ".metronome" / "docs").exists()
    assert not (repo / ".metronome" / "metronome").exists()
    assert not (repo / ".metronome" / "manifest.txt").exists()
    assert git_cmd(repo, "config", "--get", "core.hooksPath").stdout.strip() == ""
    assert not list(repo.glob("AGENTS.md.metronome.*"))
    # layout 2 preserves user-owned data; created-mode AGENTS.md must be gone
    assert "# USER HEAD" in final
    if not (repo / ".metronome").exists():
        assert not agents_path.exists()


@pytest.mark.stage0
def test_lif2_update_is_idempotent(target_repo, install, write_file, git_cmd, manifest_get):
    """LIF-2 (§3): repeated install/update is idempotent and keeps manifest decisions."""
    repo = target_repo("idempotent")
    assert install(repo).returncode == 0
    write_file(repo, "AGENTS.md", read_text(repo / "AGENTS.md") + "\n# KEEP TAIL\n")
    first = install(repo)
    assert first.returncode == 0, first.stderr
    after_first = read_text(repo / "AGENTS.md")
    assert after_first.count(BEGIN) == 1 and after_first.count(END) == 1
    assert "# KEEP TAIL" in after_first

    decisions = {k: manifest_get(repo, k) for k in ("agents_md", "hookspath_set")}
    hp = git_cmd(repo, "config", "--get", "core.hooksPath").stdout
    second = install(repo)
    assert second.returncode == 0, second.stderr
    assert read_text(repo / "AGENTS.md") == after_first
    for key, value in decisions.items():
        assert manifest_get(repo, key) == value
    assert git_cmd(repo, "config", "--get", "core.hooksPath").stdout == hp


@pytest.mark.stage1
def test_lif3_update_preserves_project_md(target_repo, install, write_file):
    """LIF-3 (§4.1, §13/Ф0.2): an edited PROJECT.md survives update."""
    repo = target_repo("project-md")
    assert install(repo).returncode == 0
    write_file(repo, ".metronome/PROJECT.md", "MY REAL SPEC\n")
    res = install(repo)
    assert res.returncode == 0, res.stderr
    assert read_text(repo / ".metronome" / "PROJECT.md").strip() == "MY REAL SPEC"
    assert any_of(res.stdout, ["saved", "сохран"])


@pytest.mark.stage1
def test_lif4_removed_kit_file_semantics(repo_copy, target_repo, install_at):
    """LIF-4 (§5.4, T1.3): wave-1 preserved removed files; layout 2 (U3) drops them."""
    kit = repo_copy("kit-lif4")
    extra = kit / "kit" / "hooks" / "extra-hook"
    extra.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
    repo = target_repo("lif4")
    script = kit / "install.sh"
    assert install_at(script, repo).returncode == 0

    manifest = read_text(repo / ".metronome" / "manifest.txt")
    layout = re.search(r"^layout=(\d+)", manifest, re.M)
    installed = repo / ".metronome" / "core" / "hooks" / "extra-hook"
    assert installed.is_file()

    extra.unlink()
    res = install_at(script, repo, "update")
    assert res.returncode == 0, res.stderr
    if layout and layout.group(1) == "2":
        # layout 2 replaces the M-zone: a file gone from kit is gone from the tree (U3)
        assert not installed.exists()
    else:
        # temporary wave-1 semantics: user data is protected, stale files remain
        assert installed.exists()


@pytest.mark.stage3
def test_lif5_ownership_invariants_and_migration(repo_copy, target_repo, install_at,
                                                 write_file, git_cmd, manifest_get):
    """LIF-5 (§6.4, spec_layout §5.2/§8): U1–U7 + layout 1 -> 2 migration."""
    kit = repo_copy("kit-lif5")
    script = kit / "install.sh"
    repo = target_repo("lif5")
    assert install_at(script, repo, "install", "profile=full", "lang=en").returncode == 0

    # ---- U1/U2 setup: edit all user-owned files and create machine state
    write_file(repo, ".metronome/PROJECT.md", "USER PROJECT SPEC\n")
    write_file(repo, ".metronome/config/protected", "main\nclaims\n")
    write_file(repo, ".metronome/config/dev-ids.txt", "id  note\npc-01  mine\n")
    write_file(repo, ".metronome/config/device", "id=pc-01\nemail=pc-01@example.com\n")
    write_file(repo, ".metronome/state/state.json", '{"schema": 1}\n')
    write_file(repo, ".metronome/state/claims/x.json", '{"task_id": "x"}\n')
    u_before = {rel: (repo / rel).read_bytes() for rel in (
        ".metronome/PROJECT.md",
        ".metronome/config/protected",
        ".metronome/config/dev-ids.txt",
        ".metronome/config/device",
    )}
    s_before = {rel: (repo / rel).read_bytes() for rel in (
        ".metronome/state/state.json",
        ".metronome/state/claims/x.json",
    )}

    # M-zone file that will disappear from the kit (U3)
    extra = kit / "kit" / "hooks" / "extra-hook"
    extra.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
    assert install_at(script, repo, "update", "profile=full", "lang=en").returncode == 0
    assert (repo / ".metronome/core/hooks/extra-hook").is_file()
    extra.unlink()

    res = install_at(script, repo, "update", "profile=full", "lang=en")
    assert res.returncode == 0, res.stderr

    # U1: no user-owned byte changed
    for rel, data in u_before.items():
        assert (repo / rel).read_bytes() == data, f"U1 violated: {rel}"
    # U2: machine state untouched
    for rel, data in s_before.items():
        assert (repo / rel).read_bytes() == data, f"U2 violated: {rel}"
    # U3: M-zone == kit set; exactly one docs set equal to manifest.lang
    assert not (repo / ".metronome/core/hooks/extra-hook").exists(), "U3: stale M file survived"
    docs = sorted(p.name for p in (repo / ".metronome/docs").iterdir() if p.is_dir())
    assert docs == [manifest_get(repo, "lang")], f"U3: docs sets {docs}"
    # U4/U5: manifest decisions survive; a second update changes nothing
    snapshot = {p.relative_to(repo).as_posix(): p.read_bytes()
                for p in (repo / ".metronome").rglob("*") if p.is_file()
                and "state/tmp" not in p.as_posix()}
    res2 = install_at(script, repo, "update")
    assert res2.returncode == 0, res2.stderr
    snapshot2 = {p.relative_to(repo).as_posix(): p.read_bytes()
                 for p in (repo / ".metronome").rglob("*") if p.is_file()
                 and "state/tmp" not in p.as_posix()}
    assert snapshot2 == snapshot, "U5: second update changed files"
    # U6: staging/trash cleaned (an optional last backup is allowed)
    leftovers = [p.name for p in (repo / ".metronome/state/tmp").iterdir()
                 if p.name.startswith(("stage.", "trash."))]
    assert not leftovers, f"U6: stale scratch: {leftovers}"
    # U7: report shape
    assert any_of(res.stdout, ["replaced", "замен"])
    assert any_of(res.stdout, ["saved", "сохран"])
    assert any_of(res.stdout, ["created", "создан"])
    assert any_of(res.stdout, ["core.hooksPath", "hookspath"])

    # ---- migration layout 1 -> 2
    legacy = target_repo("legacy")
    git_cmd(legacy, "config", "metronome.devId", "legacy-pc")
    git_cmd(legacy, "config", "metronome.email", "legacy@example.com")
    git_cmd(legacy, "config", "core.hooksPath", ".metronome/hooks")
    write_file(legacy, ".metronome/manifest.txt",
               "namespace=.metronome\nversion=0.1.0\nagents_md=injected\nhookspath_set=yes\n")
    write_file(legacy, ".metronome/PROJECT.md", "MY LEGACY SPEC\n")
    write_file(legacy, ".metronome/hooks/pre-push", "#!/bin/sh\nexit 0\n")
    write_file(legacy, ".metronome/tools/claim.py", "# legacy\n")
    write_file(legacy, ".metronome/templates/dev-ids.txt", "id  note\nold  device\n")
    write_file(legacy, ".metronome/docs/SETUP.md", "# flat legacy doc\n")
    write_file(legacy, "AGENTS.md", "# LEGACY\n")

    mig = install_at(script, legacy, "update")
    assert mig.returncode == 0, mig.stderr
    assert manifest_get(legacy, "layout") == "2"
    assert manifest_get(legacy, "profile") == "full"
    assert manifest_get(legacy, "lang") == "ru"
    assert read_text(legacy / ".metronome/PROJECT.md").strip() == "MY LEGACY SPEC"
    assert git_cmd(legacy, "config", "--get", "core.hooksPath").stdout.strip() == \
        ".metronome/core/hooks"
    assert git_cmd(legacy, "config", "--get", "metronome.devId").stdout.strip() == "legacy-pc"
    assert not (legacy / ".metronome/hooks").exists()
    assert not (legacy / ".metronome/tools").exists()
    assert not (legacy / ".metronome/templates").exists()
    assert not (legacy / ".metronome/docs/SETUP.md").exists()
    assert list(legacy.glob(".metronome.bak*")), "migration backup missing"
    assert any_of(mig.stdout, ["migrat", "legacy"])


@pytest.mark.stage5
def test_lif6_uninstall_residual_honesty(target_repo, install, run_sh, install_sh,
                                         write_file, git_cmd):
    """LIF-6 (§6.6, §13/Ф3.4): uninstall names every real residual it leaves."""
    repo = target_repo("residual")
    write_file(repo, "README.md", "main\n")
    git_cmd(repo, "add", "README.md")
    assert git_cmd(repo, "commit", "-m", "initial").returncode == 0
    assert install(repo).returncode == 0
    git_cmd(repo, "config", "metronome.email", "x@example.com")
    assert git_cmd(repo, "branch", "claims").returncode == 0
    write_file(repo, "agents/w1/tasks/t1.md", "# card\n")

    res = run_sh(install_sh, ["uninstall", "."], cwd=repo)
    assert res.returncode == 0, res.stderr
    out = res.stdout + res.stderr
    assert "metronome.email" in out, "residual git config must be reported"
    assert "claims" in out, "residual claims branch must be reported"
    assert "agents/" in out or "agents" in out, "residual agents/ must be reported"
    assert not any_of(out, ["residual check: clean", "остатков нет"]), \
        "uninstall must not claim 'clean' while traces exist"
