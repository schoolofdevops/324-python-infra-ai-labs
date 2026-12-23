"""Markdown rendering for the release report."""

from __future__ import annotations

from typing import Any


def _section(title: str, findings: list[dict[str, Any]]) -> list[str]:
    lines = [f"## {title}", ""]
    for f in findings:
        lines.append(
            f"- **{f['resource']}**: {f['reason']}. "
            f"Observed {f['observed_at']}. Next check: {f['next_check']}."
        )
    lines.append("")
    return lines


def render_markdown(report: dict[str, Any]) -> str:
    lines = [f"# Release check: {report['decision']}", "", f"Evidence as of {report['as_of']}.", ""]
    if report["blockers"]:
        lines += _section("Blockers", report["blockers"])
    if report["unknowns"]:
        lines += _section("Unknowns", report["unknowns"])
    if report["warnings"]:
        lines += _section("Warnings", report["warnings"])
    if not (report["blockers"] or report["unknowns"] or report["warnings"]):
        lines += ["No blockers, unknowns or warnings.", ""]
    return "\n".join(lines).rstrip("\n") + "\n"
