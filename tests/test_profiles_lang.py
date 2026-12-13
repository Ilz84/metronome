"""PROF-* and LANG-*: profiles, language sets, parity (spec_layout §7, spec_i18n §8)."""

from __future__ import annotations

import re

import parity
import pytest

from conftest import any_of, read_text, requires_sh

pytestmark = requires_sh

CYRILLIC = re.compile(r"[А-Яа-яЁё]")


def _manifest(repo, manifest_get, key):
    return manifest_get(repo, key)


def _exists(repo, rel):
    return (repo / ".metronome" / rel).exists()


def _docs_sets(repo):
    docs = repo / ".metronome" / "docs"
    return sorted(p.name for p in docs.iterdir() if p.is_dir()) if docs.is_dir() else []


def _lifecycle(repo, install, run_sh, install_sh):
    assert install(repo).returncode == 0
    assert run_sh(install_sh, ["status", "."], cwd=repo).returncode == 0
    assert install(repo).returncode == 0
    assert run_sh(install_sh, ["uninstall", "."], cwd=repo).returncode == 0


@pytest.mark.stage3
def test_prof1_lite(target_repo, install, run_sh, install_sh, manifest_get):
    """PROF-1 (§7.7, §13/Ф1.3): lite has rules/hooks/CLI but no process machinery."""
    repo = target_repo("lite")
    assert install(repo, "profile=lite").returncode == 0
    assert manifest_get(repo, "profile") == "lite"
    for rel in ("metronome", "manifest.txt", "core/CORE.md", "core/hooks/pre-push",
                "core/templates/PROJECT.md", "core/templates/device.sample",
                "core/templates/protected", "docs/en/SETUP.md"):
        assert _exists(repo, rel), f"lite is missing {rel}"
    for rel in ("core/tools/claim.py", "core/tools/dashboard.py",
                "core/templates/task-card.md",
                "core/templates/verdict.md", "docs/en/METHODOLOGY.md", "docs/en/ROLES.md",
                "docs/en/COORDINATION.md", "config/dev-ids.txt"):
        assert not _exists(repo, rel), f"lite must not ship {rel}"
    assert not (repo / ".metronome/state/claims").exists()

    block = read_text(repo / "AGENTS.md")
    for token in ("task take", "verdict", "claim"):
        assert token not in block.lower(), f"lite block must not describe {token!r}"
    _lifecycle(repo, install, run_sh, install_sh)


@pytest.mark.stage3
def test_prof2_standard_default(target_repo, install, run_sh, install_sh, manifest_get):
    """PROF-2 (§7.7, spec_layout §7.3): standard is the fresh default superset of lite."""
    repo = target_repo("standard")
    assert install(repo).returncode == 0
    assert manifest_get(repo, "profile") == "standard"
    for rel in ("core/templates/task-card.md", "core/templates/verdict.md",
                "docs/en/METHODOLOGY.md", "docs/en/ROLES.md"):
        assert _exists(repo, rel), f"standard is missing {rel}"
    for rel in ("core/tools/claim.py", "core/tools/dashboard.py",
                "docs/en/COORDINATION.md", "config/dev-ids.txt"):
        assert not _exists(repo, rel), f"standard must not ship {rel}"
    assert not (repo / ".metronome/state/claims").exists()
    block = read_text(repo / "AGENTS.md").lower()
    assert any_of(block, ["task", "verdict", "card", "wave"]), (
        "standard block must expose the task/verdict protocol (profile-specific sections)"
    )
    _lifecycle(repo, install, run_sh, install_sh)


@pytest.mark.stage3
def test_prof3_full_registry(target_repo, install, run_sh, install_sh, manifest_get):
    """PROF-3 (§7.7, §13/Ф1.3): full = standard + the claims registry."""
    repo = target_repo("full")
    assert install(repo, "profile=full").returncode == 0
    assert manifest_get(repo, "profile") == "full"
    for rel in ("core/tools/claim.py", "core/tools/dashboard.py",
                "docs/en/COORDINATION.md", "config/dev-ids.txt",
                "core/templates/task-card.md", "core/templates/verdict.md"):
        assert _exists(repo, rel), f"full is missing {rel}"
    assert (repo / ".metronome/state/claims").is_dir()
    protected = read_text(repo / ".metronome/config/protected")
    assert "claims" in protected.split()
    _lifecycle(repo, install, run_sh, install_sh)


@pytest.mark.stage3
@pytest.mark.parametrize("profile", ["lite", "standard", "full"])
def test_prof4_user_owned_survives_update(profile, target_repo, install, write_file):
    """PROF-4 (§4.1, §13/Ф1.1): user-owned edits survive update in every profile."""
    repo = target_repo(f"prof4-{profile}")
    assert install(repo, f"profile={profile}").returncode == 0
    write_file(repo, ".metronome/PROJECT.md", "MY PROJECT\n")
    write_file(repo, ".metronome/config/protected", "trunk\n")
    before = {
        ".metronome/PROJECT.md": (repo / ".metronome/PROJECT.md").read_bytes(),
        ".metronome/config/protected": (repo / ".metronome/config/protected").read_bytes(),
    }
    assert install(repo).returncode == 0
    for rel, data in before.items():
        assert (repo / rel).read_bytes() == data, f"update overwrote {rel}"


@pytest.mark.stage3
def test_prof5_profile_switch_full_to_standard(target_repo, install, manifest_get):
    """PROF-5 (spec_layout §7.3): switching profiles replaces M-zone, keeps U-zone."""
    repo = target_repo("prof5")
    assert install(repo, "profile=full").returncode == 0
    assert _exists(repo, "core/tools/claim.py")
    assert _exists(repo, "core/tools/dashboard.py")
    git_dummy = read_text(repo / ".metronome/config/dev-ids.txt")
    res = install(repo, "profile=standard")
    assert res.returncode == 0, res.stderr
    assert manifest_get(repo, "profile") == "standard"
    assert not _exists(repo, "core/tools/claim.py")
    assert not _exists(repo, "core/tools/dashboard.py")
    assert _exists(repo, "config/dev-ids.txt"), "user-owned dev-ids must remain"
    assert read_text(repo / ".metronome/config/dev-ids.txt") == git_dummy
    assert install(repo).returncode == 0
    assert manifest_get(repo, "profile") == "standard", "update without a flag keeps the profile"


@pytest.mark.stage3
def test_prof6_defaults(target_repo, install, manifest_get):
    """PROF-6 (spec_layout §7.3): a fresh install defaults to standard."""
    repo = target_repo("prof6")
    assert install(repo).returncode == 0
    assert manifest_get(repo, "profile") == "standard"
    assert manifest_get(repo, "lang") == "en"


# --------------------------------------------------------------------------- LANG

def _install_lang(repo, install, lang=None):
    args = (f"lang={lang}",) if lang else ()
    return install(repo, *args)


@pytest.mark.stage3
def test_lang1_en_set(target_repo, install, manifest_get):
    """LANG-1 (§14, spec_i18n §8.1): lang=en installs only docs/en and no Cyrillic."""
    repo = target_repo("lang1")
    res = _install_lang(repo, install, "en")
    assert res.returncode == 0, res.stderr
    assert _docs_sets(repo) == ["en"]
    assert manifest_get(repo, "lang") == "en"
    targets = [repo / "AGENTS.md", repo / ".metronome/core/CORE.md",
               repo / ".metronome/docs/en", repo / ".metronome/core/templates"]
    problems = []
    for target in targets:
        files = [target] if target.is_file() else [p for p in target.rglob("*") if p.is_file()]
        for path in files:
            if CYRILLIC.search(read_text(path)):
                problems.append(str(path.relative_to(repo)))
    assert not problems, f"Cyrillic in the installed en set: {problems}"


@pytest.mark.stage3
def test_lang2_ru_set(target_repo, install, manifest_get):
    """LANG-2 (§14, spec_i18n §8.2): lang=ru installs docs/ru and the ru block."""
    repo = target_repo("lang2")
    res = _install_lang(repo, install, "ru")
    assert res.returncode == 0, res.stderr
    assert _docs_sets(repo) == ["ru"]
    assert manifest_get(repo, "lang") == "ru"
    assert CYRILLIC.search(read_text(repo / "AGENTS.md")), "ru install must use the ru block"


@pytest.mark.stage3
def test_lang3_fresh_default_en(target_repo, install, manifest_get):
    """LANG-3 (§14, spec_i18n §8.3): a fresh install without lang= is en."""
    repo = target_repo("lang3")
    assert install(repo).returncode == 0
    assert manifest_get(repo, "lang") == "en"
    assert _docs_sets(repo) == ["en"]


@pytest.mark.stage3
def test_lang4_update_preserves_language(target_repo, install, manifest_get, run_metronome,
                                         repo_src):
    """LANG-4 (§14, spec_i18n §8.4): update and upgrade keep the installed language."""
    repo = target_repo("lang4")
    assert install(repo, "lang=ru").returncode == 0
    assert install(repo).returncode == 0
    assert manifest_get(repo, "lang") == "ru"
    up = run_metronome(repo, ["upgrade", str(repo_src)])
    assert up.returncode == 0, up.stdout + up.stderr
    assert manifest_get(repo, "lang") == "ru"


@pytest.mark.stage3
def test_lang5_switch_language(target_repo, install, manifest_get):
    """LANG-5 (spec_i18n §8.5): update lang=xx replaces the set and says 'lang switched'."""
    repo = target_repo("lang5")
    assert install(repo, "lang=en").returncode == 0
    res = install(repo, "lang=ru")
    assert res.returncode == 0, res.stderr
    assert _docs_sets(repo) == ["ru"]
    assert manifest_get(repo, "lang") == "ru"
    assert any_of(res.stdout, ["lang switched", "switched"])


@pytest.mark.stage3
def test_lang6_legacy_assumes_ru(target_repo, install, write_file, git_cmd, manifest_get):
    """LANG-6 (spec_i18n §8.6): a legacy install without lang is migrated as ru."""
    repo = target_repo("lang6")
    write_file(repo, ".metronome/manifest.txt",
               "namespace=.metronome\nversion=0.1.0\nagents_md=injected\nhookspath_set=yes\n")
    write_file(repo, ".metronome/docs/SETUP.md", "# flat legacy doc\n")
    write_file(repo, ".metronome/hooks/pre-push", "#!/bin/sh\nexit 0\n")
    write_file(repo, "AGENTS.md", "# LEGACY\n")
    res = install(repo)
    assert res.returncode == 0, res.stderr
    assert manifest_get(repo, "lang") == "ru"
    assert _docs_sets(repo) == ["ru"]
    assert any_of(res.stdout, ["legacy install detected", "assumed", "ru"])


@pytest.mark.stage3
def test_lang7_unsupported_language(target_repo, install):
    """LANG-7 (spec_i18n §8.7): lang=xx is refused with the list of supported values."""
    repo = target_repo("lang7")
    res = install(repo, "lang=xx")
    assert res.returncode != 0
    out = res.stdout + res.stderr
    assert any_of(out, ["unsupported lang", "not supported", "не поддерж"])
    assert "en" in out and "ru" in out


@pytest.mark.stage3
def test_lang8_cli_reports_language_and_mismatch(target_repo, install, run_metronome):
    """LANG-8 (spec_i18n §8.8): `metronome lang` reports the manifest language."""
    repo = target_repo("lang8")
    assert install(repo, "lang=en").returncode == 0
    ok = run_metronome(repo, ["lang"])
    assert ok.returncode == 0, ok.stderr
    assert "lang: en" in ok.stdout

    (repo / ".metronome/docs/en").rename(repo / ".metronome/docs/xx")
    broken = run_metronome(repo, ["lang"])
    assert broken.returncode != 0
    out = broken.stdout + broken.stderr
    assert any_of(out, ["missing", "not found", "mismatch", "integrity", "not_ready"])


@pytest.mark.stage3
def test_lang9_parity_green_and_drift_detected(repo_copy, repo_src):
    """LANG-9 (spec_i18n §7.2/§8.9): parity passes on kit and fails on a deliberate drift."""
    ok, errors, _warnings = parity.run_parity(repo_src)
    assert ok, "parity must be green on the kit tree:\n" + "\n".join(errors)

    drifted = repo_copy("kit-drift")
    ru_core = drifted / "kit" / "docs" / "ru" / "CORE.md"
    ru_core.write_text(
        read_text(ru_core) + "\n```sh\necho drift\n```\n", encoding="utf-8", newline="\n"
    )
    bad, bad_errors, _ = parity.run_parity(drifted)
    assert not bad, "a modified ru code block must be detected as drift"
    assert bad_errors
