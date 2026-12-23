"""Acceptance tests for render_markdown. Supplied; the coding agent must not edit this file."""

from __future__ import annotations

import copy
from pathlib import Path

from opsgate.adapters import collect, load_evidence
from opsgate.decision import evaluate_release
from opsgate.markdown_report import render_markdown

FIXTURES = (
    next(p for p in Path(__file__).resolve().parents if (p / "fixtures").is_dir()) / "fixtures"
)


def render(name: str) -> str:
    report = evaluate_release(collect(load_evidence(FIXTURES / f"{name}.json")))
    return render_markdown(report)


def test_ready_report_has_no_blockers_section() -> None:
    text = render("s1-healthy")
    assert text.startswith("# Release check: READY")
    assert "## Blockers" not in text


def test_blocked_report_names_the_blocker_time_and_next_check() -> None:
    text = render("s5-blocker-plus-gap")
    assert text.startswith("# Release check: BLOCKED")
    assert "## Blockers" in text
    assert "gpu-host-01" in text
    assert "PSU redundancy lost" in text
    assert "2026-12-23T09:59:20+00:00" in text
    assert "replace or reseat the failed PSU" in text


def test_unknowns_are_still_listed_when_the_release_is_blocked() -> None:
    text = render("s5-blocker-plus-gap")
    assert "## Unknowns" in text
    assert "gpu-host-02/GPU-021" in text


def test_unknown_report_has_no_blockers_section() -> None:
    text = render("s3-stale-reading")
    assert text.startswith("# Release check: UNKNOWN")
    assert "## Unknowns" in text
    assert "## Blockers" not in text


def test_report_is_not_modified() -> None:
    report = evaluate_release(collect(load_evidence(FIXTURES / "s5-blocker-plus-gap.json")))
    before = copy.deepcopy(report)
    render_markdown(report)
    assert report == before


def test_output_ends_with_one_newline() -> None:
    text = render("s2-split-gpus")
    assert text.endswith("\n") and not text.endswith("\n\n")
