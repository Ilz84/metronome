"""STA-*: static checks (rab §2, §3, §13/Ф4)."""

from __future__ import annotations

import ast
import importlib.util
import os
import re
import shutil
import sys

import pytest

from conftest import read_text, requires_sh


def _shell_files(root):
    files = [root / "install.sh", root / "bootstrap.sh", root / "kit" / "metronome"]
    files += sorted((root / "kit" / "hooks").glob("*"))
    return [p for p in files if p.is_file()]


@requires_sh
@pytest.mark.stage0
def test_sta1_sh_syntax(workspace_root, run_cmd):
    """STA-1 (§13/Ф4): `sh -n` accepts install.sh, kit/hooks/* and kit/metronome."""
    failures = []
    for path in _shell_files(workspace_root):
        res = run_cmd(["sh", "-n", str(path)], cwd=workspace_root)
        if res.returncode != 0:
            failures.append(f"{path.relative_to(workspace_root)}: {res.stderr.strip()}")
    assert not failures, "\n".join(failures)


@pytest.mark.stage0
def test_sta2_py_compile(workspace_root, run_cmd):
    """STA-2 (§13/Ф4): claim.py (and future kit/*.py) compiles."""
    py_files = sorted((workspace_root / "kit").rglob("*.py"))
    py_files = [p for p in py_files if "__pycache__" not in p.parts]
    assert py_files, "expected at least kit/tools/claim.py"
    res = run_cmd([sys.executable, "-m", "py_compile", *[str(p) for p in py_files]],
                  cwd=workspace_root)
    assert res.returncode == 0, res.stderr


@pytest.mark.stage0
def test_sta3_ruff(workspace_root, run_cmd):
    """STA-3 (§13/Ф4): `ruff check .` mirror of CI."""
    if importlib.util.find_spec("ruff") is not None:
        cmd = [sys.executable, "-m", "ruff", "check", "."]
    elif shutil.which("ruff"):
        # Termux ships ruff as a standalone package, not as a Python module.
        cmd = [shutil.which("ruff"), "check", "."]
    else:
        pytest.skip("ruff is not installed in this environment (uv sync --dev or pkg install ruff)")
    res = run_cmd(cmd, cwd=workspace_root)
    assert res.returncode == 0, res.stdout + res.stderr


@pytest.mark.stage0
def test_sta4_stdlib_only(workspace_root):
    """STA-4 (§2, §3): kit Python imports are stdlib-only."""
    stdlib = set(sys.stdlib_module_names)
    problems = []
    for path in sorted((workspace_root / "kit").rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        tree = ast.parse(read_text(path), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".", 1)[0]
                    if top not in stdlib:
                        problems.append(f"{path}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    continue
                if node.module is None:
                    continue
                top = node.module.split(".", 1)[0]
                if top not in stdlib:
                    problems.append(f"{path}: from {node.module}")
    assert not problems, "\n".join(problems)


@pytest.mark.stage0
def test_sta5_no_crlf_in_shell(workspace_root, git_cmd):
    """STA-5 (§13/Ф4): no CRLF in committed sh files (Windows CI safety)."""
    res = git_cmd(workspace_root, "ls-files", "-z")
    assert res.returncode == 0, res.stderr
    bad = []
    for rel in res.stdout.split("\0"):
        if not rel:
            continue
        path = workspace_root / rel
        if not path.is_file():
            continue
        is_shell = (
            rel.endswith(".sh")
            or rel == "kit/metronome"
            or rel.startswith("kit/hooks/")
            or rel.startswith("tests/") and rel.endswith(".sh")
        )
        if not is_shell:
            continue
        data = path.read_bytes()
        if b"\r" in data:
            bad.append(rel)
    assert not bad, f"CRLF found in: {bad}"


@pytest.mark.stage0
def test_sta6_environment_contract(workspace_root):
    """STA-6 (§2): .python-version, dev group, no requirements.txt."""
    assert read_text(workspace_root / ".python-version").strip() == "3.12"
    pyproject = read_text(workspace_root / "pyproject.toml")
    assert re.search(r"^dev\s*=\s*\[[^\]]*pytest", pyproject, re.M), "pytest in dev group"
    assert re.search(r"^dev\s*=\s*\[[^\]]*pytest-xdist", pyproject, re.M), "pytest-xdist in dev group"
    assert re.search(r"^dev\s*=\s*\[[^\]]*ruff", pyproject, re.M), "ruff in dev group"
    assert "dependencies" in pyproject
    assert not (workspace_root / "requirements.txt").exists()
    # No runtime dependencies: the project dependency list must be empty.
    assert re.search(r"^dependencies\s*=\s*\[\s*\]", pyproject, re.M), "no runtime dependencies"


@requires_sh
@pytest.mark.stage0
def test_sta7_shellcheck(workspace_root, run_cmd):
    """STA-7 (§13/Ф4): shellcheck clean; opt-in via METRONOME_SHELLCHECK=1."""
    if os.environ.get("METRONOME_SHELLCHECK") != "1":
        pytest.skip("shellcheck is opt-in: set METRONOME_SHELLCHECK=1 to run it")
    if shutil.which("shellcheck") is None:
        pytest.skip("shellcheck not installed (set METRONOME_SHELLCHECK=1 after installing it)")
    files = [p for p in _shell_files(workspace_root) if p.is_file()]
    res = run_cmd(["shellcheck", *[str(p) for p in files]], cwd=workspace_root)
    assert res.returncode == 0, res.stdout + res.stderr


@pytest.mark.stage3
def test_sta8_no_cyrillic_in_en_set(workspace_root):
    """STA-8 (§14, spec_i18n §4.1): the en set has no Cyrillic characters."""
    targets = [
        workspace_root / "install.sh",
        workspace_root / "bootstrap.sh",
        workspace_root / "AGENTS-BLOCK.md",
        workspace_root / "kit" / "metronome",
        workspace_root / "kit" / "hooks",
        workspace_root / "kit" / "tools",
        workspace_root / "kit" / "docs" / "en",
        workspace_root / "kit" / "templates" / "en",
    ]
    cyrillic = re.compile(r"[А-Яа-яЁё]")
    problems = []
    for target in targets:
        if not target.exists():
            continue
        files = [target] if target.is_file() else [
            p for p in target.rglob("*") if p.is_file() and "__pycache__" not in p.parts
        ]
        for path in files:
            if path.suffix in {".pyc"}:
                continue
            text = read_text(path)
            for lineno, line in enumerate(text.splitlines(), 1):
                if cyrillic.search(line):
                    problems.append(f"{path.relative_to(workspace_root)}:{lineno}: {line.strip()[:80]}")
    assert not problems, "Cyrillic in the en set:\n" + "\n".join(problems)


@pytest.mark.stage0
def test_sta9_release_check_trigger(workspace_root):
    """STA-9: release-check is reachable — tag pushes must trigger the workflow."""
    text = read_text(workspace_root / ".github" / "workflows" / "ci.yml")
    assert "release-check:" in text, "release-check job is missing"
    assert re.search(r"(?m)^\s+tags:\s*\[\s*['\"]v\*['\"]\s*\]", text), (
        "on.push must include tags: ['v*']; otherwise the tag-only release-check "
        "job is dead code"
    )


@pytest.mark.stage0
def test_sta10_agent_block_budget(workspace_root):
    """STA-10: the managed agent block stays within its 15-line budget.

    The block is the agent router: its whole point is the first hop. It already
    grew past its budget once unnoticed (rab_reconcile: 20 lines after T3.2).
    """
    for name in ("AGENTS-BLOCK.md", "AGENTS-BLOCK.ru.md"):
        lines = read_text(workspace_root / name).splitlines()
        assert len(lines) <= 15, f"{name} grew past the 15-line budget ({len(lines)})"
