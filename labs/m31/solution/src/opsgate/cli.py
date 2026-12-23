"""Command line entry point: opsgate release-check."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from opsgate.adapters import EvidenceError, collect, load_evidence
from opsgate.decision import evaluate_release
from opsgate.markdown_report import render_markdown


def render_text(report: dict[str, Any]) -> str:
    lines = [f"Decision: {report['decision']}"]
    for title, key in (
        ("Blockers", "blockers"),
        ("Unknowns", "unknowns"),
        ("Warnings", "warnings"),
    ):
        if report[key]:
            lines.append(f"{title}:")
            for f in report[key]:
                lines.append(
                    f"  - {f['resource']}: {f['reason']}"
                    f" (observed {f['observed_at']}; next check: {f['next_check']})"
                )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="opsgate")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("release-check", help="decide whether the release can go ahead")
    check.add_argument("--evidence", required=True, type=Path, help="evidence bundle (JSON)")
    check.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        evidence = collect(load_evidence(args.evidence))
    except EvidenceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    report = evaluate_release(evidence)
    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    elif args.format == "markdown":
        print(render_markdown(report), end="")
    else:
        print(render_text(report))
    return int(report["exit_code"])
