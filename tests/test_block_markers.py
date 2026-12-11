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


def _assert_refused(repo, res, before):
    assert res.returncode != 0
    assert (repo / "AGENTS.md").read_bytes() == before, "AGENTS.md must be left untouched"
    backup = repo / ".metronome.bak"
    assert backup.is_file() and backup.read_bytes() == before
    assert any_of(res.stdout + res.stderr, ["without", "unpaired", "marker", "before", "маркер"])


@pytest.mark.stage1
def test_blk_u2_end_without_begin_refuses(target_repo, install, write_file):
    """BLK-U2 (§4.2): end without begin is refused, not silently appended to."""
    repo = target_repo("end-only")
    original = "# USER HEAD\n\n<!-- metronome:end -->\n# TAIL\n"
    write_file(repo, "AGENTS.md", original)
    before = (repo / "AGENTS.md").read_bytes()

    res = install(repo)
    _assert_refused(repo, res, before)


@pytest.mark.stage1
def test_blk_u3_duplicate_blocks_refused(target_repo, install, write_file):
    """BLK-U3 (§4.2): two managed blocks are ambiguous and must be refused."""
    repo = target_repo("duplicate")
    original = (
        "# HEAD\n\n"
        "<!-- metronome:begin v0.0.9 -->\nold one\n<!-- metronome:end -->\n\n"
        "<!-- metronome:begin v0.0.8 -->\nold two\n<!-- metronome:end -->\n"
    )
    write_file(repo, "AGENTS.md", original)
    before = (repo / "AGENTS.md").read_bytes()

    res = install(repo)
    _assert_refused(repo, res, before)


@pytest.mark.stage1
def test_blk_u4_end_before_begin_refuses(target_repo, install, write_file):
    """BLK-U4 (§4.2): an end marker before the begin marker is not a valid block."""
    repo = target_repo("reversed")
    original = (
        "# HEAD\n\n"
        "<!-- metronome:end -->\n"
        "stray tail\n"
        "<!-- metronome:begin v0.0.9 -->\n"
        "stale body\n"
    )
    write_file(repo, "AGENTS.md", original)
    before = (repo / "AGENTS.md").read_bytes()

    res = install(repo)
    _assert_refused(repo, res, before)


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


@pytest.mark.stage1
def test_blk_u5_end_trailing_blanks_normalized(target_repo, install, write_file):
    """BLK-U5 (§4.2): trailing blanks on an END marker are tolerated and normalized."""
    repo = target_repo("end-blanks")
    write_file(
        repo,
        "AGENTS.md",
        "# HEAD\n\n<!-- metronome:begin v0.0.9 -->\nOLD\n<!-- metronome:end -->   \n\n# TAIL\n",
    )

    res = install(repo)
    assert res.returncode == 0, res.stderr
    text = read_text(repo / "AGENTS.md")
    assert text.count(BEGIN) == 1 and text.count(END) == 1
    assert "OLD" not in text
    assert text.rstrip().endswith("# TAIL")

    first = (repo / "AGENTS.md").read_bytes()
    res2 = install(repo)
    assert res2.returncode == 0, res2.stderr
    assert (repo / "AGENTS.md").read_bytes() == first, "second install must be idempotent"


@pytest.mark.stage1
def test_blk_u6_indented_begin_refused(target_repo, install, write_file):
    """BLK-U6 (§4.2): an indented BEGIN marker is non-canonical and must be refused."""
    repo = target_repo("indented-begin")
    original = "# HEAD\n\n  <!-- metronome:begin v0.0.9 -->\nbody\n<!-- metronome:end -->\n"
    write_file(repo, "AGENTS.md", original)
    before = (repo / "AGENTS.md").read_bytes()

    res = install(repo)
    _assert_refused(repo, res, before)


@pytest.mark.stage1
def test_blk_u7_same_line_markers_refused(target_repo, install, write_file):
    """BLK-U7 (§4.2): begin and end on the same line is refused."""
    repo = target_repo("same-line")
    original = "# HEAD\n<!-- metronome:begin v0.0.9 --> inline <!-- metronome:end -->\n"
    write_file(repo, "AGENTS.md", original)
    before = (repo / "AGENTS.md").read_bytes()

    res = install(repo)
    _assert_refused(repo, res, before)


@pytest.mark.stage1
def test_blk_u8_end_in_prose_refused(target_repo, install, write_file):
    """BLK-U8 (§4.2): an END marker embedded in prose is not a canonical end."""
    repo = target_repo("end-prose")
    original = (
        "# HEAD\n"
        "<!-- metronome:begin v0.0.9 -->\n"
        "body\n"
        "## Notes: see <!-- metronome:end --> above\n"
    )
    write_file(repo, "AGENTS.md", original)
    before = (repo / "AGENTS.md").read_bytes()

    res = install(repo)
    _assert_refused(repo, res, before)


@pytest.mark.stage1
def test_blk_u9_uninstall_leaves_half_block(target_repo, run_sh, install_sh, write_file):
    """BLK-U9 (§4.2): uninstall of a half block warns and still completes (rc 0)."""
    repo = target_repo("half-uninstall")
    write_file(repo, "AGENTS.md", "# HEAD\n<!-- metronome:begin v0.0.9 -->\nstale\n")

    res = run_sh(install_sh, ["uninstall", "."], cwd=repo)
    assert res.returncode == 0, res.stderr
    text = read_text(repo / "AGENTS.md")
    assert BEGIN in text, "half block must be left in place"
    assert any_of(res.stdout + res.stderr, ["marker", "remain", "unpaired", "canonical"])
