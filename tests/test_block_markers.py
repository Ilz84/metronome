"""BLK-*: the managed AGENTS.md block (rab §4.2)."""

from __future__ import annotations

import pytest

from conftest import any_of, read_text, requires_sh

pytestmark = requires_sh

BEGIN = "<!-- metronome:begin"
END = "<!-- metronome:end -->"


@pytest.mark.stage1
def test_blk_u1_unpaired_begin_refuses(target_repo, install, write_file):
    """BLK-U1 (§4.2, §13/Ф0.1): begin without end -> refusal, tail intact, backup."""
    repo = target_repo("unpaired")
    original = (
        "# USER HEAD\n\n"
        "<!-- metronome:begin v0.1.0 -->\n"
        "stale block body\n"
        "# USER IMPORTANT SECTION\n"
    )
    write_file(repo, "AGENTS.md", original)
    before = (repo / "AGENTS.md").read_bytes()

    res = install(repo)
    assert res.returncode != 0
    assert (repo / "AGENTS.md").read_bytes() == before, "AGENTS.md must be left untouched"
    backup = repo / ".metronome.bak"
    assert backup.is_file() and backup.read_bytes() == before
    assert any_of(res.stdout + res.stderr, ["without", "unpaired", "непарн", "marker", "маркер"])


@pytest.mark.stage1
def test_blk_p1_pair_replacement_keeps_tail(target_repo, install, write_file):
    """BLK-P1 (§4.2): replacing the block preserves content before/after it."""
    repo = target_repo("pair")
    body = (
        "# HEAD\n\n"
        "<!-- metronome:begin v0.0.9 -->\n"
        "OLD BLOCK CONTENT\n"
        "<!-- metronome:end -->\n"
        "\n# TAIL\n"
    )
    write_file(repo, "AGENTS.md", body)
    res = install(repo)
    assert res.returncode == 0, res.stderr
    text = read_text(repo / "AGENTS.md")
    assert text.startswith("# HEAD\n")
    assert text.rstrip().endswith("# TAIL")
    assert text.count(BEGIN) == 1 and text.count(END) == 1
    assert "v0.0.9" not in text, "marker version must be refreshed"
    assert "OLD BLOCK CONTENT" not in text

    first = text
    res2 = install(repo)
    assert res2.returncode == 0, res2.stderr
    assert read_text(repo / "AGENTS.md") == first, "block must not duplicate"


@pytest.mark.stage1
def test_blk_c1_crlf_markers(target_repo, install, run_sh, install_sh):
    """BLK-C1 (§4.2 family, Windows): CRLF markers are paired and the tail survives."""
    repo = target_repo("crlf")
    body = (
        "# HEAD\r\n"
        "\r\n"
        "<!-- metronome:begin v0.0.9 -->\r\n"
        "OLD\r\n"
        "<!-- metronome:end -->\r\n"
        "\r\n"
        "# TAIL\r\n"
    )
    (repo / "AGENTS.md").write_bytes(body.encode("utf-8"))
    res = install(repo)
    assert res.returncode == 0, res.stderr
    data = (repo / "AGENTS.md").read_bytes()
    text = data.decode("utf-8", errors="replace")
    assert "# TAIL" in text, "user tail lost while handling CRLF markers"
    assert END in text, "end marker lost while handling CRLF markers"
    assert "OLD" not in text

    un = run_sh(install_sh, ["uninstall", "."], cwd=repo)
    assert un.returncode == 0, un.stderr
    if (repo / "AGENTS.md").exists():
        text = read_text(repo / "AGENTS.md")
        assert BEGIN not in text
        assert "# TAIL" in text
