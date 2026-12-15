"""DOC-*: paths mentioned in docs exist (rab §5.1–5.3, §13/Ф0.3–0.7)."""

from __future__ import annotations

import re

import pytest

from conftest import read_text, requires_sh

pytestmark = requires_sh

PATH_RE = re.compile(r"((?:\.metronome|agents|claims)/[A-Za-z0-9_.\-/]+)")
# Runtime/user-created paths that docs legitimately mention but the installer does not seed.
WHITELIST = {
    ".metronome/state/state.json",
    ".metronome/config/device",
}
TRAILING = ".,;:)]}`'\""


def _doc_sources(root):
    sources = [root / "README.md", root / "AGENTS-BLOCK.md"]
    for sub in ("kit/docs/en", "kit/docs"):
        directory = root / sub
        if directory.is_dir():
            sources.extend(sorted(directory.glob("*.md")))
            break
    for sub in ("kit/templates/en", "kit/templates"):
        directory = root / sub
        if directory.is_dir():
            sources.extend(p for p in sorted(directory.iterdir()) if p.is_file())
            break
    return [p for p in sources if p.is_file()]


def _tokens(text):
    for raw in PATH_RE.findall(text):
        token = raw.rstrip(TRAILING)
        if not token or token.endswith("/"):
            continue
        if any(ch in token for ch in "<>*$"):
            continue
        yield token


@pytest.mark.stage1
def test_doc1_every_documented_path_exists(target_repo, install, repo_src):
    """DOC-1 (§5.1–5.3, §7.6): no dangling `.metronome/…`, `agents/…`, `claims/…`."""
    repo = target_repo("docs1")
    # Full profile is the reference tree: it ships the full canonical set that docs
    # describe; profile-specific omissions are covered by PROF-*.
    assert install(repo, "profile=full").returncode == 0

    missing = []
    for src in _doc_sources(repo_src):
        text = read_text(src)
        for token in _tokens(text):
            if token in WHITELIST:
                continue
            if token.startswith(".metronome/"):
                rel = token[len(".metronome/"):]
                if not rel:
                    continue
                target = repo / ".metronome" / rel
            elif token.startswith("agents/"):
                if token == "agents/":
                    continue
                target = repo / token
            else:  # claims/... is a branch layout, not an installed file tree
                target = repo_src / token
            if not target.exists():
                missing.append(f"{src.name}: {token}")

    # Known regressions the test must catch (spec_tests §7.12.5).
    assert not missing, "documented paths that do not exist after install:\n" + "\n".join(missing)


@pytest.mark.stage1
def test_doc3_standard_en_first_run_is_honest(target_repo, install, git_cmd, write_file,
                                              run_metronome):
    """DOC-3 (T1.5/T5.1): the default standard/en install has no dead first-run path."""
    repo = target_repo("docs3")
    assert install(repo, "profile=standard", "lang=en").returncode == 0
    write_file(repo, ".metronome/PROJECT.md", "# Project\n\nREAL SPEC\n")
    write_file(repo, ".metronome/config/device", "id=pc-01\nemail=pc-01@example.com\n")
    assert git_cmd(repo, "add", "-A").returncode == 0
    assert git_cmd(repo, "commit", "-m", "install").returncode == 0

    start = run_metronome(repo, ["start"])
    assert start.returncode == 0, start.stdout + start.stderr
    assert "READY" in start.stdout
    assert "task new" in start.stdout, "standard first run must point at card creation"

    take = run_metronome(repo, ["task", "take", "t1"])
    assert take.returncode == 4, "registry commands must fail clearly without profile=full"
    assert "profile=full" in take.stdout

    for rel in ("core/CORE.md", "docs/en/SETUP.md", "docs/en/METHODOLOGY.md",
                "docs/en/ROLES.md", "core/templates/task-card.md",
                "core/templates/verdict.md"):
        assert (repo / ".metronome" / rel).is_file(), f"standard is missing {rel}"
    for rel in ("docs/en/COORDINATION.md", "core/tools/claim.py", "config/dev-ids.txt"):
        assert not (repo / ".metronome" / rel).exists(), f"standard must not ship {rel}"


@pytest.mark.stage1
def test_doc2_no_broken_manual_worktree_recipe(repo_src):
    """DOC-2 (§4.3, §13/Ф0.4): the broken manual worktree command is gone."""
    coord = repo_src / "kit" / "docs" / "en" / "COORDINATION.md"
    if not coord.is_file():
        coord = repo_src / "kit" / "docs" / "COORDINATION.md"
    if not coord.is_file():
        pytest.skip("no COORDINATION.md in the kit")
    text = read_text(coord)
    assert "git worktree add" not in text, (
        "COORDINATION documents a manual worktree recipe; DOC-2 requires it to be "
        "reproducible in a temp repo (or removed in favour of the CLI registry)"
    )


BOOTSTRAP_URL_RE = re.compile(
    r"raw\.githubusercontent\.com/Ilz84/metronome/([^/\s`]+)/bootstrap\.sh"
)
USER_DOCS = (
    "README.md",
    "README.en.md",
    "kit/docs/en/GUIDE.md",
    "kit/docs/ru/GUIDE.md",
    "kit/docs/en/SETUP.md",
    "kit/docs/ru/SETUP.md",
)


@pytest.mark.stage1
def test_doc4_user_docs_use_moving_latest_bootstrap_tag(workspace_root):
    """DOC-4: all user docs share one moving `latest` URL, not a pinned release."""
    problems = []
    for rel in USER_DOCS:
        text = read_text(workspace_root / rel)
        refs = BOOTSTRAP_URL_RE.findall(text)
        if not refs:
            problems.append(f"{rel}: no bootstrap URL found")
        for ref in refs:
            if ref != "latest":
                problems.append(f"{rel}: pinned bootstrap ref {ref!r}")
    assert not problems, "\n".join(problems)
