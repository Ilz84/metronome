"""Shared test bench: the only place with git/sh subprocess plumbing.

Everything runs inside pytest ``tmp_path``; the working tree is never modified
(works/spec_tests.md §1, §3). E2E tests use ``sh <repo>/install.sh ...`` and the
installed ``.metronome/metronome`` CLI.
"""

from __future__ import annotations

import itertools
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

# Never copied into the sandbox checkout.
_IGNORE = {
    ".git",
    ".slim",
    ".venv",
    "tests",
    ".github",
    "works",
    "review",
    "__pycache__",
    ".pytest_cache",
}

_SANDBOX_TOP_LEVEL = (
    "install.sh",
    "bootstrap.sh",
    "AGENTS-BLOCK.md",
    "AGENTS-BLOCK.ru.md",
    "VERSION",
    "README.md",
    "DESIGN.md",
    "RESEARCH.md",
    "LICENSE",
    ".gitattributes",
    ".gitignore",
)

SH_AVAILABLE = shutil.which("sh") is not None
requires_sh = pytest.mark.skipif(
    not SH_AVAILABLE, reason="POSIX sh not found; run the suite from Git Bash"
)


def pytest_xdist_auto_num_workers(config):
    """Cap ``-n auto``: heavy git/sh e2e starve each other on wide/thermal hosts.

    This firstresult hook shadows xdist's ``PYTEST_XDIST_AUTO_NUM_WORKERS``;
    use an explicit ``-n N`` to override the cap.
    """
    return min(os.cpu_count() or 1, 4)


def _ignore_dir(_dir, names):
    return [n for n in names if n in _IGNORE]


def any_of(output: str, needles) -> bool:
    """Language-tolerant assertion helper (installer output may be translated)."""
    out = (output or "").lower()
    return any(str(n).lower() in out for n in needles)


def read_text(path: Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="replace")


@pytest.fixture(scope="session")
def workspace_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def repo_src(tmp_path_factory) -> Path:
    """Sandbox copy of the kit checkout (read-only for tests)."""
    dest = tmp_path_factory.mktemp("repo-src")
    for name in _SANDBOX_TOP_LEVEL:
        src = REPO_ROOT / name
        if src.is_file():
            shutil.copy2(src, dest / name)
    shutil.copytree(
        REPO_ROOT / "kit",
        dest / "kit",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    return dest


@pytest.fixture
def repo_copy(repo_src, tmp_path):
    """Mutable copy of the sandbox checkout (for 'file removed from kit' cases)."""

    def make(name: str = "kit-copy") -> Path:
        dest = tmp_path / name
        shutil.copytree(repo_src, dest)
        return dest

    return make


@pytest.fixture
def sandbox_env(tmp_path):
    home = tmp_path / "home"
    tmp = home / "tmp"
    tmp.mkdir(parents=True)
    env = os.environ.copy()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY"):
        env.pop(key, None)
    env.update(
        {
            "HOME": str(home),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(home / ".gitconfig"),
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "Test Agent",
            "GIT_AUTHOR_EMAIL": "agent@example.com",
            "GIT_COMMITTER_NAME": "Test Agent",
            "GIT_COMMITTER_EMAIL": "agent@example.com",
            "TMPDIR": str(tmp),
            "TEMP": str(tmp),
            "TMP": str(tmp),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPYCACHEPREFIX": str(home / "pycache"),
            "METRONOME_PYTHON": sys.executable,
        }
    )
    return env


@pytest.fixture
def run_cmd(sandbox_env):
    def run(argv, cwd, timeout=60, input_text=None, env=None):
        merged = dict(sandbox_env)
        if env:
            merged.update({k: str(v) for k, v in env.items()})
        kwargs = {}
        if input_text is None:
            # No inherited stdin: an interactive prompt in a non-TTY test gets
            # EOF instead of blocking the whole pytest run.
            kwargs["stdin"] = subprocess.DEVNULL
        else:
            kwargs["input"] = input_text
        return subprocess.run(
            [str(a) for a in argv],
            cwd=str(cwd),
            env=merged,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            **kwargs,
        )

    return run


@pytest.fixture
def git_cmd(run_cmd):
    def git(repo, *args, timeout=60):
        return run_cmd(["git", *args], cwd=repo, timeout=timeout)

    return git


@pytest.fixture
def install_sh(repo_src) -> Path:
    return repo_src / "install.sh"


@pytest.fixture
def run_sh(run_cmd):
    """`sh <script> ...` with the sandbox environment."""

    def run(script: Path, args, cwd, timeout=60, env=None, input_text=None):
        return run_cmd(["sh", str(script), *args], cwd=cwd, timeout=timeout,
                       env=env, input_text=input_text)

    return run


# ---------------------------------------------------------------------------
# Fresh-install template cache (speed only; no behaviour change).
#
# `sh install.sh install .` is deterministic and costs ~2s of Windows process
# spawns. Tests that merely need *a valid fresh install* (no legacy state, no
# user-owned AGENTS.md/`.metronome`, no foreign core.hooksPath) can reuse a
# session-cached tree instead of shelling out again. Anything else - updates,
# legacy migration, marker refusal, foreign hooks, unknown args - runs the real
# installer untouched.
_PROFILE_VALUES = ("lite", "standard", "full")
_LANG_VALUES = ("en", "ru")


def _template_key(repo: Path, extra) -> str | None:
    """A cache key iff a pure fresh install is provably replayable, else None."""
    for token in extra:
        if token.startswith("profile="):
            if token.split("=", 1)[1] not in _PROFILE_VALUES:
                return None
        elif token.startswith("lang="):
            if token.split("=", 1)[1] not in _LANG_VALUES:
                return None
        else:
            return None
    # The installer would merge with these; never replay over user-owned state.
    for rel in (".metronome", ".metronome.bak", "AGENTS.md", ".gitattributes", ".gitignore"):
        if (repo / rel).exists():
            return None
    cfg = repo / ".git" / "config"
    if cfg.is_file():
        text = cfg.read_text(encoding="utf-8", errors="replace").lower()
        if "metronome" in text or "hookspath" in text:
            return None
    return "|".join(sorted(extra)) or "default"


class _CachedInstall:
    """Minimal stand-in for ``subprocess.CompletedProcess`` from a real install."""

    def __init__(self, stdout: str, stderr: str):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = 0
        self.args = None


def _template_env():
    env = os.environ.copy()
    env.update(
        {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    return env


@pytest.fixture(scope="session")
def _install_templates(tmp_path_factory):
    """Session cache of pristine installed trees, one per (profile, lang) combo."""
    return {"root": tmp_path_factory.mktemp("install-templates"), "cache": {}}


@pytest.fixture
def install(run_sh, install_sh, git_cmd, _install_templates):
    def run(repo: Path, *extra, timeout=60):
        key = _template_key(repo, extra)
        if key is None:
            return run_sh(install_sh, ["install", ".", *extra], cwd=repo, timeout=timeout)

        cache = _install_templates["cache"]
        if key not in cache:
            tmpl = _install_templates["root"] / key.replace("|", "_").replace("=", "-")
            tmpl.mkdir(parents=True)
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=str(tmpl),
                           check=True, env=_template_env())
            built = run_sh(install_sh, ["install", ".", "--no-init", *extra],
                           cwd=tmpl, timeout=timeout)
            assert built.returncode == 0, built.stderr
            hooks = subprocess.run(
                ["git", "-C", str(tmpl), "config", "--get", "core.hooksPath"],
                capture_output=True, text=True, env=_template_env(),
            ).stdout.strip()
            assert hooks, "template install did not configure core.hooksPath"
            cache[key] = {"path": tmpl, "stdout": built.stdout,
                          "stderr": built.stderr, "hooks": hooks}
        template = cache[key]
        shutil.copytree(template["path"], repo, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns(".git"))
        git_cmd(repo, "config", "core.hooksPath", template["hooks"])
        return _CachedInstall(template["stdout"], template["stderr"])

    return run


@pytest.fixture
def install_at(run_sh):
    """Install/update using an arbitrary checkout (e.g. a mutable kit copy)."""

    def run(script: Path, repo: Path, command: str = "install", *extra, timeout=60):
        return run_sh(script, [command, ".", *extra], cwd=repo, timeout=timeout)

    return run


@pytest.fixture
def target_repo(tmp_path, git_cmd):
    counter = itertools.count(1)

    def make(name: str = "repo") -> Path:
        repo = tmp_path / f"{name}-{next(counter)}"
        repo.mkdir(parents=True, exist_ok=False)
        assert git_cmd(repo, "init", "-b", "main").returncode == 0
        git_cmd(repo, "config", "user.name", "Test Agent")
        git_cmd(repo, "config", "user.email", "agent@example.com")
        git_cmd(repo, "config", "core.autocrlf", "false")
        return repo

    return make


class Remote:
    def __init__(self, path: Path, git_cmd, run_cmd):
        self.path = path
        self._git = git_cmd
        self._run = run_cmd

    def clone(self, name: str) -> Path:
        dest = self.path.parent / name
        if dest.exists():
            shutil.rmtree(dest, onerror=_rmtree_onerror)
        res = self._run(
            ["git", "clone", "--quiet", self.path.as_posix(), dest.as_posix()],
            cwd=self.path.parent,
        )
        assert res.returncode == 0, res.stderr
        self._git(dest, "config", "user.name", "Test Agent")
        self._git(dest, "config", "user.email", "agent@example.com")
        self._git(dest, "config", "core.autocrlf", "false")
        return dest

    def clone_pair(self, a: str = "clone-a", b: str = "clone-b"):
        return self.clone(a), self.clone(b)


def _rmtree_onerror(func, path, _exc):
    """Windows: git objects are read-only; retry after chmod."""
    try:
        os.chmod(path, 0o700)
        func(path)
    except OSError:
        pass


@pytest.fixture
def bare_remote(tmp_path, git_cmd, run_cmd):
    counter = itertools.count(1)

    def make(name: str = "remote") -> Remote:
        path = tmp_path / f"{name}-{next(counter)}.git"
        res = run_cmd(["git", "init", "--bare", "-b", "main", path.as_posix()], cwd=tmp_path)
        assert res.returncode == 0, res.stderr
        return Remote(path, git_cmd, run_cmd)

    return make


def _git_root(git_cmd, cwd: Path) -> Path:
    res = git_cmd(cwd, "rev-parse", "--show-toplevel")
    assert res.returncode == 0, res.stderr
    return Path(res.stdout.strip())


@pytest.fixture
def run_metronome(git_cmd, run_cmd):
    def run(repo: Path, args, timeout=60, env=None):
        root = _git_root(git_cmd, repo)
        cli = root / ".metronome" / "metronome"
        assert cli.is_file(), f"installed CLI not found: {cli}"
        return run_cmd(["sh", str(cli), *args], cwd=repo, timeout=timeout, env=env)

    return run


@pytest.fixture
def run_claim(git_cmd, run_cmd, repo_src):
    def run(repo: Path, args, timeout=60, env=None):
        root = _git_root(git_cmd, repo)
        candidates = [
            root / ".metronome/core/tools/claim.py",
            root / ".metronome/tools/claim.py",
            repo_src / "kit/tools/claim.py",  # claim-only e2e: kit source is the same file
        ]
        for candidate in candidates:
            if candidate.is_file():
                return run_cmd([sys.executable, str(candidate), *args],
                               cwd=repo, timeout=timeout, env=env)
        raise AssertionError(f"claim.py not found under {root}/.metronome or the sandbox kit")

    return run


@pytest.fixture
def write_file():
    def write(repo: Path, rel: str, text: str) -> Path:
        path = Path(repo) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    return write


@pytest.fixture
def manifest_get():
    def get(repo: Path, key: str) -> str:
        path = Path(repo) / ".metronome" / "manifest.txt"
        if not path.is_file():
            return ""
        for line in read_text(path).splitlines():
            if line.startswith(key + "="):
                return line.split("=", 1)[1]
        return ""

    return get


@pytest.fixture
def hooks_dir(git_cmd):
    """The active hooks directory (semantic: layout 1 or 2)."""

    def get(repo: Path) -> Path:
        res = git_cmd(repo, "config", "--get", "core.hooksPath")
        value = res.stdout.strip()
        if not value:
            raise AssertionError("core.hooksPath is not set")
        path = Path(value)
        return path if path.is_absolute() else Path(repo) / path

    return get
