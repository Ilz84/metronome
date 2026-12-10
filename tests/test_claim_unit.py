"""CU-*: pure functions of claim.py (imported from the sandbox kit)."""

from __future__ import annotations

import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from conftest import requires_sh

pytestmark = requires_sh


@pytest.fixture(scope="module")
def claim(repo_src):
    path = repo_src / "kit" / "tools" / "claim.py"
    spec = importlib.util.spec_from_file_location("claim_under_test", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["claim_under_test"] = module
    spec.loader.exec_module(module)
    return module


def _claim(mod, **overrides):
    data = mod.build_claim("task1", "A", "pc-a", "agent/A/task1", 1800)
    data.update(overrides)
    return data


@pytest.mark.stage0
def test_cu1_decide(claim):
    """CU-1 (§5.4): decide distinguishes free / self / other / expired."""
    now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    stamp = now.strftime(claim.TS_FMT)
    existing = _claim(claim, owner="A", heartbeat_at=stamp, ttl_seconds=1800)
    assert claim.decide(None, "A", now=now) == "free"
    assert claim.decide(existing, "A", now=now) == "held_by_self"
    assert claim.decide(existing, "B", now=now) == "held_by_other"
    later = now + timedelta(hours=2)
    assert claim.decide(existing, "B", now=later) == "free"
    assert claim.decide(existing, "B", now=now, force=True) == "free"


@pytest.mark.stage0
def test_cu2_carry_over(claim):
    """CU-2 (§5.4): carry_over transfers prev_owners, head and progress."""
    existing = _claim(
        claim,
        owner="A",
        head="a" * 40,
        head_branch="agent/A/task1",
        progress="half done",
        prev_owners=["X"],
    )
    new = _claim(claim, owner="B", heartbeat_at=None)
    result = claim.carry_over(new, existing)
    assert result["prev_owners"] == ["X", "A"]
    assert result["head"] == "a" * 40
    assert result["head_branch"] == "agent/A/task1"
    assert result["progress"] == "half done"


@pytest.mark.stage0
def test_cu3_is_expired(claim):
    """CU-3 (§5.4): ttl<=0, broken timestamps and missing stamps are expired."""
    now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    stamp = now.strftime(claim.TS_FMT)
    fresh = _claim(claim, heartbeat_at=stamp, ttl_seconds=1800)
    assert claim.is_expired(fresh, now=now) is False
    assert claim.is_expired(_claim(claim, heartbeat_at=stamp, ttl_seconds=0), now=now) is True
    assert claim.is_expired(_claim(claim, heartbeat_at="not-a-timestamp"), now=now) is True
    no_stamp = _claim(claim, heartbeat_at=None, started_at=None)
    assert claim.is_expired(no_stamp, now=now) is True


@pytest.mark.stage0
def test_cu4_parse_claims(claim):
    """CU-4 (§5.4): `_` templates and broken JSON are skipped."""
    files = {
        "claims/_template.json": '{"task_id": "template"}',
        "claims/good.json": '{"task_id": "good", "owner": "A"}',
        "claims/broken.json": "{not json",
        "claims/also.json": '{"task_id": "also", "owner": "B"}',
        "claims/README.md": "not a claim",
    }
    parsed = claim.parse_claims(files)
    assert sorted(item["task_id"] for item in parsed) == ["also", "good"]


@pytest.mark.stage0
def test_cu5_invalid_task_ids(claim):
    """CU-5 (§5.4): paths, `..` and `_`-prefixed ids are rejected."""
    for bad in ("../escape", "a/b", "a\\b", "_hidden", ".", "..", ""):
        assert not claim._valid_task_id(bad), f"must reject {bad!r}"
        with pytest.raises(ValueError):
            claim._claim_path({"dir": "claims"}, bad)
    for good in ("task-1", "T6.1", "wave_2"):
        assert claim._valid_task_id(good)
        assert claim._claim_path({"dir": "claims"}, good) == f"claims/{good}.json"


@pytest.mark.stage1
def test_cu6_is_contention_samples(claim):
    """CU-6 (§5.4, §13/Ф0.8): only CAS races are contention, real failures are not."""
    races = [
        "! [rejected] claims -> claims (non-fast-forward)\nerror: failed to push some refs",
        " ! [rejected] claims -> claims (fetch first)",
    ]
    for sample in races:
        assert claim._is_contention(sample) is True, sample
    failures = [
        "! [remote rejected] claims -> claims (protected branch hook declined)\n"
        "error: failed to push some refs",
        "! [remote rejected] claims -> claims (pre-receive hook declined)",
        "fatal: unable to access 'https://example.com/r.git/': Could not resolve host: example.com",
    ]
    for sample in failures:
        assert claim._is_contention(sample) is False, sample


@pytest.mark.stage1
def test_cu7_retry_exhaustion_is_contended(claim, monkeypatch, capsys):
    """CU-7 (§5.4, §13/Ф0.8): exhausted retries -> CONTENDED (3), not HELD/ERROR."""
    monkeypatch.setattr(claim, "repo_root", lambda _cwd: "repo")
    monkeypatch.setattr(claim, "fetch", lambda *_a, **_k: "base")
    monkeypatch.setattr(claim, "read_file", lambda *_a, **_k: None)
    monkeypatch.setattr(claim, "commit_with_change", lambda *_a, **_k: "deadbeef")
    monkeypatch.setattr(
        claim, "push", lambda *_a, **_k: (False, "! [rejected] claims -> claims (non-fast-forward)")
    )
    args = SimpleNamespace(task="task1", owner="A", pc_id="A", branch_name=None,
                           ttl=1800, note="", remote="origin", branch="claims", dir="claims")
    rc = claim.op_claim(args)
    captured = capsys.readouterr()
    assert rc == claim.RC_CONTENDED == 3
    assert "HELD_BY_OTHER" not in captured.out
    assert "CONTENDED" in captured.err
