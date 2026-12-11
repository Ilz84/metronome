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


@pytest.mark.stage5
def test_rel2_tags_are_honest(workspace_root, git_cmd):
    """REL-2 (§7.5, rab §13/Ф0.6): every release tag is self-consistent or its gap
    is documented in the current CHANGELOG (legacy tags created before CHANGELOG)."""
    tags = [t for t in git_cmd(workspace_root, "tag", "--list", "v*").stdout.split() if t]
    assert tags, "expected at least one release tag (shallow clone? run: git fetch --tags)"

    current_changelog = read_text(workspace_root / "CHANGELOG.md")
    for tag in tags:
        version = tag[1:]
        assert re.fullmatch(r"\d+\.\d+\.\d+", version), f"bad tag name: {tag}"

        tagged_version = git_cmd(workspace_root, "show", f"{tag}:VERSION")
        assert tagged_version.returncode == 0, f"{tag} has no VERSION file"
        assert tagged_version.stdout.strip() == version, (
            f"{tag} contains VERSION={tagged_version.stdout.strip()!r}"
        )

        has_changelog = git_cmd(
            workspace_root, "cat-file", "-e", f"{tag}:CHANGELOG.md"
        ).returncode == 0
        if has_changelog:
            tagged_changelog = git_cmd(workspace_root, "show", f"{tag}:CHANGELOG.md").stdout
            assert re.search(rf"^##\s+{re.escape(version)}\b", tagged_changelog, re.M), (
                f"{tag} has no CHANGELOG section for {version}"
            )
        else:
            assert tag in current_changelog, (
                f"legacy tag {tag} has no CHANGELOG; the current CHANGELOG must document the gap"
            )
