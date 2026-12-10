"""REL-*: VERSION / CHANGELOG / tag consistency (rab §7.5, §13/Ф3.6)."""

from __future__ import annotations

import re

import pytest

from conftest import read_text


@pytest.mark.stage5
def test_rel1_version_changelog_tag(workspace_root, git_cmd):
    """REL-1 (§7.5): VERSION format, CHANGELOG section with the block diff, tag match."""
    version = read_text(workspace_root / "VERSION").strip()
    assert re.fullmatch(r"\d+\.\d+\.\d+", version), f"bad VERSION: {version!r}"

    changelog = workspace_root / "CHANGELOG.md"
    assert changelog.is_file(), "CHANGELOG.md is required for releases"
    text = read_text(changelog)
    match = re.search(rf"^##\s+{re.escape(version)}\b.*$", text, re.M)
    assert match, f"CHANGELOG.md has no section for {version}"
    section = text[match.end():]
    next_section = re.search(r"^##\s+", section, re.M)
    if next_section:
        section = section[: next_section.start()]
    assert "metronome:begin" in section, "version section must include the managed-block diff"

    tags = git_cmd(workspace_root, "tag", "--points-at", "HEAD").stdout.split()
    if tags:
        assert f"v{version}" in tags, f"HEAD tag(s) {tags} do not match v{version}"
