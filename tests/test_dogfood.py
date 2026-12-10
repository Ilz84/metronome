"""DOG-*: the repository dogfoods metronome; CI job wiring (rab §7.6, §13/Ф3.6)."""

from __future__ import annotations

import re

import pytest

from conftest import read_text


@pytest.mark.stage5
def test_dog1_repo_is_dogfooded(workspace_root, git_cmd):
    """DOG-1 (§7.6): AGENTS.md has paired markers; the manifest is committed and matches VERSION."""
    agents = workspace_root / "AGENTS.md"
    assert agents.is_file()
    text = read_text(agents)
    assert "<!-- metronome:begin" in text
    assert "<!-- metronome:end -->" in text

    tracked = git_cmd(workspace_root, "ls-files", "--error-unmatch", ".metronome/manifest.txt")
    assert tracked.returncode == 0, "dogfooded repository must commit .metronome/manifest.txt"

    manifest = read_text(workspace_root / ".metronome" / "manifest.txt")
    match = re.search(r"^version=(.+)$", manifest, re.M)
    assert match, "manifest has no version"
    assert match.group(1).strip() == read_text(workspace_root / "VERSION").strip()


@pytest.mark.stage5
def test_dog2_ci_has_dogfood_job(workspace_root):
    """DOG-2 (§7.6, §8.3): CI runs update idempotence and a clean uninstall on a checkout."""
    workflow = workspace_root / ".github" / "workflows" / "ci.yml"
    assert workflow.is_file()
    text = read_text(workflow)
    assert "dogfood:" in text, "no dogfood job in ci.yml"
    assert "install.sh update" in text
    assert "git diff --exit-code -- .metronome/PROJECT.md" in text
    assert "install.sh uninstall" in text
