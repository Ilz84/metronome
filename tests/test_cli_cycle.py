"""CLI-*: full task cycle through the installed .metronome/metronome."""

from __future__ import annotations

import json
import re

import pytest

from conftest import read_text, requires_sh

pytestmark = requires_sh

NEXT_RE = re.compile(r"^next: .+$")


def _ready_repo(remote, git_cmd, install, write_file, name="repo", lang=None):
    repo = remote.clone(name)
    extra = (f"lang={lang}",) if lang else ()
    res = install(repo, "profile=full", *extra)
    assert res.returncode == 0, res.stderr
    write_file(repo, ".metronome/PROJECT.md", "# Project\n\nMY REAL SPEC\n")
    write_file(repo, ".metronome/config/device", "id=pc-01\nemail=pc-01@example.com\n")
    git_cmd(repo, "add", "-A")
    commit = git_cmd(repo, "commit", "-m", "install")
    assert commit.returncode == 0, commit.stderr
    assert git_cmd(repo, "push", "-u", "origin", "main").returncode == 0
    return repo


def _assert_next(res):
    lines = [line for line in res.stdout.splitlines() if line.strip()]
    assert lines, "no stdout"
    assert NEXT_RE.match(lines[-1]), f"last stdout line is not 'next: ...': {lines[-1]!r}"


@pytest.mark.stage2
def test_cli1_full_cycle(bare_remote, git_cmd, install, write_file, run_metronome):
    """CLI-1 (§15, T2.1): start -> task new -> take -> heartbeat -> verdict -> merge -> release."""
    remote = bare_remote("cli1")
    repo = _ready_repo(remote, git_cmd, install, write_file, "a")

    events = []

    start = run_metronome(repo, ["start"])
    events.append(start)
    assert start.returncode == 0, start.stderr
    assert "READY" in start.stdout
    _assert_next(start)
    assert "task new" in start.stdout

    new = run_metronome(repo, ["task", "new", "t1", "--wave", "w1", "--zone", "tests/"])
    events.append(new)
    assert new.returncode == 0, new.stderr
    assert "CREATED agents/w1/tasks/t1.md" in new.stdout
    _assert_next(new)

    git_cmd(repo, "add", "-A")
    git_cmd(repo, "commit", "-m", "task card")
    git_cmd(repo, "push", "origin", "main")

    take = run_metronome(repo, ["task", "take", "t1"])
    events.append(take)
    assert take.returncode == 0, take.stderr
    assert "CLAIMED t1 by pc-01" in take.stdout
    _assert_next(take)

    assert git_cmd(repo, "checkout", "-B", "agent/pc-01/t1", "origin/main").returncode == 0
    write_file(repo, "tests/impl.txt", "work\n")
    git_cmd(repo, "add", "tests/impl.txt")
    git_cmd(repo, "commit", "-m", "work")
    assert git_cmd(repo, "push", "-u", "origin", "agent/pc-01/t1").returncode == 0

    heartbeat = run_metronome(repo, ["task", "heartbeat", "t1", "--progress", "half"])
    events.append(heartbeat)
    assert heartbeat.returncode == 0, heartbeat.stderr
    assert "HEARTBEAT t1" in heartbeat.stdout
    _assert_next(heartbeat)

    head = git_cmd(repo, "rev-parse", "HEAD").stdout.strip()
    verdict = run_metronome(repo, ["verdict", "new", "t1", "--sha", head])
    events.append(verdict)
    assert verdict.returncode == 0, verdict.stderr
    assert "CREATED agents/w1/verdicts/t1.md" in verdict.stdout
    _assert_next(verdict)

    text = read_text(repo / "agents/w1/verdicts/t1.md")
    assert "<dev-id>" not in text, "dev-id placeholder must be substituted"
    assert "<topic>" not in text, "topic placeholder must be substituted"
    assert "agent/pc-01/t1" in text, "reviewed branch must be substituted, not left as a placeholder"

    verdict_path = repo / "agents/w1/verdicts/t1.md"
    text = read_text(verdict_path).replace("**APPROVE** | **REJECT**", "**APPROVE**")
    verdict_path.write_text(text, encoding="utf-8", newline="\n")
    git_cmd(repo, "add", "agents/w1/verdicts/t1.md")
    git_cmd(repo, "commit", "-m", "verdict")
    git_cmd(repo, "push", "origin", "agent/pc-01/t1")

    merge = run_metronome(repo, ["merge", "t1", "--base", "main"])
    events.append(merge)
    assert merge.returncode == 0, merge.stderr
    assert "MERGED t1 -> main" in merge.stdout
    _assert_next(merge)

    release = run_metronome(repo, ["task", "release", "t1"])
    events.append(release)
    assert release.returncode == 0, release.stderr
    assert "RELEASED t1" in release.stdout
    _assert_next(release)

    for res in events:
        _assert_next(res)


@pytest.mark.stage2
def test_cli5_merge_rejects_reject(bare_remote, git_cmd, install, write_file, run_metronome):
    """CLI-5: merge refuses a REJECT verdict and never reports MERGED."""
    remote = bare_remote("cli5")
    repo = _ready_repo(remote, git_cmd, install, write_file, "a")

    assert run_metronome(repo, ["start"]).returncode == 0

    new = run_metronome(repo, ["task", "new", "t1", "--wave", "w1", "--zone", "tests/"])
    assert new.returncode == 0, new.stderr

    git_cmd(repo, "add", "-A")
    git_cmd(repo, "commit", "-m", "task card")
    git_cmd(repo, "push", "origin", "main")

    take = run_metronome(repo, ["task", "take", "t1"])
    assert take.returncode == 0, take.stderr

    assert git_cmd(repo, "checkout", "-B", "agent/pc-01/t1", "origin/main").returncode == 0
    write_file(repo, "tests/impl.txt", "work\n")
    git_cmd(repo, "add", "tests/impl.txt")
    git_cmd(repo, "commit", "-m", "work")
    assert git_cmd(repo, "push", "-u", "origin", "agent/pc-01/t1").returncode == 0

    head = git_cmd(repo, "rev-parse", "HEAD").stdout.strip()
    verdict = run_metronome(repo, ["verdict", "new", "t1", "--sha", head])
    assert verdict.returncode == 0, verdict.stderr

    verdict_path = repo / "agents/w1/verdicts/t1.md"
    text = read_text(verdict_path).replace("**APPROVE** | **REJECT**", "**REJECT** - not ready")
    verdict_path.write_text(text, encoding="utf-8", newline="\n")
    git_cmd(repo, "add", "agents/w1/verdicts/t1.md")
    git_cmd(repo, "commit", "-m", "verdict")
    git_cmd(repo, "push", "origin", "agent/pc-01/t1")

    merge = run_metronome(repo, ["merge", "t1", "--base", "main"])
    assert merge.returncode != 0
    assert "MERGED" not in merge.stdout
    assert "REJECT" in merge.stdout

    base_log = git_cmd(repo, "log", "--format=%s", "main").stdout
    assert "merge(t1)" not in base_log


@pytest.mark.stage2
def test_cli6_merge_rejects_code_after_verdict(bare_remote, git_cmd, install, write_file,
                                                run_metronome):
    """CLI-6 (§13/Ф0.6): a verdict cannot approve later, unreviewed code."""
    remote = bare_remote("cli6")
    repo = _ready_repo(remote, git_cmd, install, write_file, "a")

    assert run_metronome(repo, ["start"]).returncode == 0
    new = run_metronome(repo, ["task", "new", "t1", "--wave", "w1", "--zone", "tests/"])
    assert new.returncode == 0, new.stderr
    git_cmd(repo, "add", "-A")
    git_cmd(repo, "commit", "-m", "task card")
    git_cmd(repo, "push", "origin", "main")

    assert run_metronome(repo, ["task", "take", "t1"]).returncode == 0
    assert git_cmd(repo, "checkout", "-B", "agent/pc-01/t1", "origin/main").returncode == 0

    write_file(repo, "tests/impl.txt", "reviewed\n")
    git_cmd(repo, "add", "tests/impl.txt")
    git_cmd(repo, "commit", "-m", "reviewed work")
    assert git_cmd(repo, "push", "-u", "origin", "agent/pc-01/t1").returncode == 0

    head = git_cmd(repo, "rev-parse", "HEAD").stdout.strip()
    verdict = run_metronome(repo, ["verdict", "new", "t1", "--sha", head])
    assert verdict.returncode == 0, verdict.stderr
    verdict_path = repo / "agents/w1/verdicts/t1.md"
    text = read_text(verdict_path).replace("**APPROVE** | **REJECT**", "**APPROVE** - ok")
    verdict_path.write_text(text, encoding="utf-8", newline="\n")
    git_cmd(repo, "add", "agents/w1/verdicts/t1.md")
    git_cmd(repo, "commit", "-m", "verdict")
    assert git_cmd(repo, "push", "origin", "agent/pc-01/t1").returncode == 0

    write_file(repo, "tests/late.txt", "unreviewed\n")
    git_cmd(repo, "add", "tests/late.txt")
    git_cmd(repo, "commit", "-m", "late unreviewed work")
    assert git_cmd(repo, "push", "origin", "agent/pc-01/t1").returncode == 0

    merge = run_metronome(repo, ["merge", "t1", "--base", "main"])
    assert merge.returncode != 0
    assert "MERGED" not in merge.stdout
    assert "after the reviewed sha" in merge.stdout
    assert "merge(t1)" not in git_cmd(repo, "log", "--format=%s", "main").stdout


@pytest.mark.stage2
def test_cli2_idempotent_commands(bare_remote, git_cmd, install, write_file, run_metronome):
    """CLI-2 (§15, T2.1): repeated start/status/new/take do not duplicate state."""
    remote = bare_remote("cli2")
    repo = _ready_repo(remote, git_cmd, install, write_file, "a")

    for _ in range(2):
        res = run_metronome(repo, ["start"])
        assert res.returncode == 0, res.stderr
    for _ in range(2):
        res = run_metronome(repo, ["status"])
        assert res.returncode == 0, res.stderr

    for _ in range(2):
        res = run_metronome(repo, ["task", "new", "t1", "--wave", "w1", "--zone", "tests/"])
        assert res.returncode == 0, res.stderr
    assert len(list((repo / "agents/w1/tasks").glob("t1.md"))) == 1

    for _ in range(2):
        res = run_metronome(repo, ["task", "take", "t1"])
        assert res.returncode == 0, res.stderr
        assert "CLAIMED t1" in res.stdout
    listing = run_metronome(repo, ["task", "list"])
    assert listing.returncode == 0, listing.stderr
    assert listing.stdout.count("- t1 ") == 1


@pytest.mark.stage2
def test_cli3_state_json(bare_remote, git_cmd, install, write_file, run_metronome):
    """CLI-3 (§15, T2.2): state.json is valid and current after each operation."""
    remote = bare_remote("cli3")
    repo = _ready_repo(remote, git_cmd, install, write_file, "a")
    state_path = repo / ".metronome/state/state.json"

    checks = [
        (["start"], "start"),
        (["task", "new", "t1", "--wave", "w1", "--zone", "tests/"], "task new"),
        (["task", "take", "t1"], "task take"),
    ]
    for args, _label in checks:
        res = run_metronome(repo, args)
        assert res.returncode == 0, res.stderr
        assert state_path.is_file(), "state.json must exist after a writing command"
        data = json.loads(read_text(state_path))
        for key in ("schema", "updated_at", "updated_by", "install", "device", "hooks",
                    "checks", "result", "warnings", "claims", "events"):
            assert key in data, f"state.json missing {key}"
        assert isinstance(data["install"], dict)
        for key in ("version", "profile", "lang", "layout"):
            assert key in data["install"]
        assert isinstance(data["events"], list)
    assert any(event.get("token") == "CLAIMED" for event in data["events"])


@pytest.mark.stage3
def test_cli4_contract_is_language_independent(bare_remote, git_cmd, install, write_file,
                                               run_metronome):
    """CLI-4 (§14, spec_i18n §8.11): rc and machine tokens are identical for en and ru."""
    def cycle(lang, name):
        repo = _ready_repo(remote, git_cmd, install, write_file, name, lang=lang)
        results = []
        sequence = [
            ["task", "new", "t1", "--wave", "w1", "--zone", "tests/"],
            ["task", "take", "t1"],
            ["task", "heartbeat", "t1", "--progress", "p"],
            ["task", "release", "t1"],
            ["status"],
        ]
        for args in sequence:
            res = run_metronome(repo, args)
            token = res.stdout.split()[0] if res.stdout.split() else ""
            results.append((res.returncode, token))
            _assert_next(res)
        return results

    remote = bare_remote("cli4")
    en = cycle("en", "en")
    ru = cycle("ru", "ru")
    assert en == ru, (en, ru)
    assert [rc for rc, _ in en] == [0, 0, 0, 0, 0]


@pytest.mark.stage2
def test_cli7_zone_special_chars_are_literal(target_repo, install, run_metronome):
    """CLI-7 (§6.4): --zone with '&' or '|' renders literally, never corrupting sed."""
    repo = target_repo("cli7")
    install(repo)

    res = run_metronome(repo, ["task", "new", "t1", "--wave", "w1", "--zone", "src/a&b"])
    assert res.returncode == 0, res.stderr
    _assert_next(res)
    card1 = read_text(repo / "agents/w1/tasks/t1.md")
    assert "src/a&b" in card1

    res2 = run_metronome(repo, ["task", "new", "t2", "--wave", "w1", "--zone", "src/x|src/y"])
    assert res2.returncode == 0, res2.stderr
    _assert_next(res2)
    card2 = read_text(repo / "agents/w1/tasks/t2.md")
    assert "src/x|src/y" in card2


@pytest.mark.stage2
def test_cli8_verdict_role_special_chars_are_literal(bare_remote, git_cmd, install, write_file,
                                                      run_metronome):
    """CLI-8 (§6.9): --role with '&' renders literally, not the sed whole-match."""
    remote = bare_remote("cli8")
    repo = _ready_repo(remote, git_cmd, install, write_file, "a")

    res = run_metronome(repo, ["task", "new", "t1", "--wave", "w1", "--zone", "tests/"])
    assert res.returncode == 0, res.stderr
    git_cmd(repo, "add", "-A")
    git_cmd(repo, "commit", "-m", "task card")
    assert git_cmd(repo, "push", "origin", "main").returncode == 0
    assert git_cmd(repo, "checkout", "-B", "agent/pc-01/t1", "origin/main").returncode == 0

    res = run_metronome(repo, ["verdict", "new", "t1", "--role", "Q&A"])
    assert res.returncode == 0, res.stderr
    _assert_next(res)
    verdict = read_text(repo / "agents/w1/verdicts/t1.md")
    assert "Q&A" in verdict


@pytest.mark.stage2
def test_cli9_status_prefers_manifest_version(target_repo, install, run_metronome, write_file,
                                              workspace_root):
    """CLI-9 (§6.3): status reports the manifest version, not the stale state.json one."""
    repo = target_repo("cli9")
    install(repo)

    res = run_metronome(repo, ["task", "new", "t1", "--wave", "w1", "--zone", "tests/"])
    assert res.returncode == 0, res.stderr

    state_path = repo / ".metronome/state/state.json"
    assert state_path.is_file(), "a writing command must create state.json"
    data = json.loads(read_text(state_path))
    data["install"]["version"] = "9.9.9"
    write_file(repo, ".metronome/state/state.json", json.dumps(data))

    res = run_metronome(repo, ["status"])
    assert res.returncode == 0, res.stderr
    real = read_text(workspace_root / "VERSION").strip()
    assert f"v{real}" in res.stdout
    # The manifest is the installed truth: the install line must carry it, not the
    # stale snapshot. The stale value legitimately surfaces only in the drift note
    # ("(state cache: v9.9.9; run: metronome doctor)"), so it is not asserted absent.
    install_line = next(
        line for line in res.stdout.splitlines() if line.startswith("install:")
    )
    assert install_line.startswith(f"install: v{real} ")
