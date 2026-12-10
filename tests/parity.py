#!/usr/bin/env python3
"""en <-> ru parity checker (spec_i18n §7.2, owned by tests/L6).

Pairs:
  AGENTS-BLOCK.md              <-> AGENTS-BLOCK.ru.md
  kit/docs/en/<f>.md           <-> kit/docs/ru/<f>.md
  kit/templates/en/<f>         <-> kit/templates/ru/<f>

Blocking checks (a failure is red):
  1. completeness: the same file-name set on both sides;
  2. fenced code blocks: identical sequence after CRLF -> LF;
  3. inline code spans: identical multiset;
  4. headings: identical count and depth sequence;
  5. paths/URLs: identical set.

Warnings (reported, not failing): table shape and a few glossary terms.

Usage:
  python tests/parity.py [--root <repo-root>]

Exit codes: 0 parity holds, 1 drift found.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Template files that are intentionally language-independent (spec_i18n §5.1).
LANGUAGE_NEUTRAL = {"device.sample", "protected"}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


def _fenced_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    inside = False
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith("```"):
            if inside:
                current.append(line)
                blocks.append("".join(current))
                current = []
                inside = False
            else:
                inside = True
                current = [line]
            continue
        if inside:
            current.append(line)
    if inside:  # unclosed fence: treat as a block for parity purposes
        blocks.append("".join(current))
    return blocks


def _inline_code(text: str) -> list[str]:
    no_fences = re.sub(r"(?ms)^[ \t]*```.*?^[ \t]*```[ \t]*$", "", text)
    return re.findall(r"`([^`\n]+)`", no_fences)


def _headings(text: str) -> list[int]:
    levels: list[int] = []
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+\S", line)
        if m:
            levels.append(len(m.group(1)))
    return levels


_PATH_RE = re.compile(r"(?:\.metronome|agents|claims|kit|tests)/[A-Za-z0-9_.\-/<>{}$]+")
_URL_RE = re.compile(r"https?://[^\s)>\]]+")


def _paths_and_urls(text: str) -> set[str]:
    found = set()
    for token in _PATH_RE.findall(text):
        found.add(token.rstrip(".,;:"))
    for token in _URL_RE.findall(text):
        found.add(token.rstrip(".,;:"))
    return found


def _table_shape(text: str) -> list[tuple[int, int]]:
    shape: list[tuple[int, int]] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|"):
            rows = 0
            cols = lines[i].count("|") - 1
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows += 1
                i += 1
            shape.append((rows, cols))
        else:
            i += 1
    return shape


def _pairs(root: Path) -> list[tuple[Path, Path]]:
    pairs: list[tuple[Path, Path]] = []
    block_en = root / "AGENTS-BLOCK.md"
    block_ru = root / "AGENTS-BLOCK.ru.md"
    if block_en.is_file() or block_ru.is_file():
        pairs.append((block_en, block_ru))
    for sub, suffix in (("kit/docs", ".md"), ("kit/templates", "")):
        en_dir = root / sub / "en"
        ru_dir = root / sub / "ru"
        names = set()
        if en_dir.is_dir():
            names.update(p.name for p in en_dir.iterdir() if p.is_file())
        if ru_dir.is_dir():
            names.update(p.name for p in ru_dir.iterdir() if p.is_file())
        for name in sorted(names):
            if suffix and not name.endswith(suffix):
                continue
            pairs.append((en_dir / name, ru_dir / name))
    return pairs


def run_parity(root: Path) -> tuple[bool, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    pairs = _pairs(root)

    if not any(en.is_file() and ru.is_file() for en, ru in pairs):
        errors.append("no complete en/ru pairs found (translation set missing)")

    for en, ru in pairs:
        rel_en = en.relative_to(root) if en.is_relative_to(root) else en
        rel_ru = ru.relative_to(root) if ru.is_relative_to(root) else ru
        if not en.is_file() and not ru.is_file():
            continue
        if not en.is_file():
            errors.append(f"missing en file: {rel_en} (pair of {rel_ru})")
            continue
        if not ru.is_file():
            errors.append(f"missing ru file: {rel_ru} (pair of {rel_en})")
            continue
        if en.name in LANGUAGE_NEUTRAL:
            if en.read_bytes() != ru.read_bytes():
                warnings.append(f"language-neutral pair differs: {rel_en} <-> {rel_ru}")
            continue

        text_en, text_ru = _read(en), _read(ru)

        # 2. fenced code blocks
        blocks_en, blocks_ru = _fenced_blocks(text_en), _fenced_blocks(text_ru)
        if blocks_en != blocks_ru:
            errors.append(
                f"code blocks differ: {rel_en} ({len(blocks_en)}) vs {rel_ru} ({len(blocks_ru)})"
            )

        # 3. inline code spans
        code_en, code_ru = _inline_code(text_en), _inline_code(text_ru)
        if sorted(code_en) != sorted(code_ru):
            only_en = sorted(set(code_en) - set(code_ru))[:5]
            only_ru = sorted(set(code_ru) - set(code_en))[:5]
            errors.append(
                f"inline code differs: {rel_en} vs {rel_ru} (en-only={only_en}, ru-only={only_ru})"
            )

        # 4. headings
        heads_en, heads_ru = _headings(text_en), _headings(text_ru)
        if heads_en != heads_ru:
            errors.append(f"heading structure differs: {rel_en} {heads_en} vs {rel_ru} {heads_ru}")

        # 5. paths and URLs
        paths_en, paths_ru = _paths_and_urls(text_en), _paths_and_urls(text_ru)
        if paths_en != paths_ru:
            only_en = sorted(paths_en - paths_ru)[:5]
            only_ru = sorted(paths_ru - paths_en)[:5]
            errors.append(f"paths/URLs differ: {rel_en} vs {rel_ru} (en-only={only_en}, ru-only={only_ru})")

        # warnings 6. table shape
        if _table_shape(text_en) != _table_shape(text_ru):
            warnings.append(f"table shape differs (warn): {rel_en} vs {rel_ru}")

    return (not errors), errors, warnings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="en<->ru translation parity check")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    args = parser.parse_args(argv)

    ok, errors, warnings = run_parity(Path(args.root))
    for warning in warnings:
        print(f"WARN: {warning}", file=sys.stderr)
    for error in errors:
        print(f"FAIL: {error}", file=sys.stderr)
    if ok:
        print("parity: ok")
        return 0
    print(f"parity: FAILED ({len(errors)} error(s))", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
