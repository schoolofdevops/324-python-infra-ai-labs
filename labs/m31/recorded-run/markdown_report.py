"""Markdown rendering for the release report."""

from __future__ import annotations

from typing import Any


def _bullets(findings: list[dict[str, Any]]) -> list[str]:
    return [
        f"- **{f['resource']}**: {f['reason']}. "
        f"Observed {f['observed_at']}. Next check: {f['next_check']}."
        for f in findings
    ]


def render_markdown(report: dict[str, Any]) -> str:
    decision = report["decision"]
    lines = [f"# Release check: {decision}", "", f"Evidence as of {report['as_of']}.", ""]
    if decision == "BLOCKED":
        lines += ["## Blockers", ""] + _bullets(report["blockers"]) + [""]
    elif decision == "UNKNOWN":
        lines += ["## Unknowns", ""] + _bullets(report["unknowns"]) + [""]
    else:
        lines += ["No blockers, unknowns or warnings.", ""]
    if report["warnings"]:
        lines += ["## Warnings", ""] + _bullets(report["warnings"]) + [""]
    return "\n".join(lines).rstrip("\n") + "\n"
