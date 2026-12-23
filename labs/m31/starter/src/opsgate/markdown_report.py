"""Markdown rendering for the release report. An agent writes this file in the lab."""

from __future__ import annotations

from typing import Any


def render_markdown(report: dict[str, Any]) -> str:
    raise NotImplementedError("render_markdown is delegated to the coding agent")
