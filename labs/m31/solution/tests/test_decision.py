"""Acceptance tests for the release decision: one row per policy scenario."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from opsgate.adapters import collect, load_evidence
from opsgate.decision import evaluate_release

FIXTURES = (
    next(p for p in Path(__file__).resolve().parents if (p / "fixtures").is_dir()) / "fixtures"
)


def report(name: str) -> dict[str, Any]:
    return evaluate_release(collect(load_evidence(FIXTURES / f"{name}.json")))


@pytest.mark.parametrize(
    ("name", "decision", "exit_code"),
    [
        ("s1-healthy", "READY", 0),
        ("s2-split-gpus", "BLOCKED", 1),
        ("s3-stale-reading", "UNKNOWN", 1),
        ("s4-invalid-200", "BLOCKED", 1),
        ("s5-blocker-plus-gap", "BLOCKED", 1),
    ],
)
def test_scenario_verdict(name: str, decision: str, exit_code: int) -> None:
    result = report(name)
    assert result["decision"] == decision
    assert result["exit_code"] == exit_code


def test_blocked_keeps_the_unknowns_list() -> None:
    result = report("s5-blocker-plus-gap")
    assert [b["resource"] for b in result["blockers"]] == ["gpu-host-01"]
    assert [u["resource"] for u in result["unknowns"]] == ["gpu-host-02/GPU-021"]


def test_split_gpus_names_only_the_placement_gap() -> None:
    result = report("s2-split-gpus")
    assert [b["resource"] for b in result["blockers"]] == ["fleet"]
    assert result["unknowns"] == []


def test_stale_reading_is_never_a_blocker() -> None:
    result = report("s3-stale-reading")
    assert result["blockers"] == []
    assert len(result["unknowns"]) == 1


def test_every_finding_names_resource_reason_time_and_next_check() -> None:
    result = report("s5-blocker-plus-gap")
    for finding in result["blockers"] + result["unknowns"]:
        assert finding["resource"]
        assert finding["reason"]
        assert finding["observed_at"]
        assert finding["next_check"]
