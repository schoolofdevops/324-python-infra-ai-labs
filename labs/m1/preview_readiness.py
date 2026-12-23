#!/usr/bin/env python3
"""Read-only release readiness preview for M1 (opsgate preview).

Evaluates a synthetic release evidence JSON bundle across rack power, host disk,
telemetry freshness, single-node GPU placement, and HTTP inference schema.

Exit codes:
  0 -> READY
  1 -> BLOCKED or UNKNOWN (both halt deployment; BLOCKED takes precedence)
  2 -> usage error or unreadable evidence (missing file, malformed JSON, unusable field)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

MAX_AGE_SECONDS = 300
CRITICAL_DISK_GIB = 10.0
WARN_DISK_GIB = 25.0
DEFAULT_REQUIRED_GPUS = 2


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def classify_disk_gib(free_disk_gib: Any) -> str:
    """Classify host free disk space using Course 324 canonical bands."""
    if not _is_number(free_disk_gib) or free_disk_gib < 0:
        return "UNKNOWN"
    if free_disk_gib < CRITICAL_DISK_GIB:
        return "CRITICAL"
    if free_disk_gib < WARN_DISK_GIB:
        return "WARN"
    return "OK"


def has_valid_completion(body: Any) -> bool:
    """Return True only when body carries a non-empty choices[0].message.content."""
    if not isinstance(body, dict):
        return False
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        return False
    first = choices[0]
    if not isinstance(first, dict):
        return False
    message = first.get("message")
    if not isinstance(message, dict):
        return False
    content = message.get("content")
    return isinstance(content, str) and bool(content.strip())


def evaluate_bundle(bundle: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Evaluate release readiness and return (report_dict, exit_code)."""
    service = str(bundle.get("service", "support-llm"))
    required_gpus = int(bundle.get("required_single_node_gpus", DEFAULT_REQUIRED_GPUS))
    hosts = bundle["hosts"]

    blockers: list[str] = []
    unknowns: list[str] = []
    eligible_hosts: list[str] = []

    for host in hosts:
        if not isinstance(host, dict):
            unknowns.append("host_entry: malformed non-object host record")
            continue

        hostname = str(host.get("hostname", "<missing-hostname>"))
        rack = str(host.get("rack", "<missing-rack>"))
        label = f"{hostname} ({rack})"

        age = host.get("telemetry_age_seconds")
        if not _is_number(age) or age < 0 or age > MAX_AGE_SECONDS:
            unknowns.append(
                f"{label}: stale or invalid telemetry_age_seconds={age!r} (max {MAX_AGE_SECONDS}s)"
            )
            continue

        power_redundant = host.get("power_redundant")
        free_disk_gib = host.get("free_disk_gib")
        free_gpus = host.get("free_gpus")
        disk_status = classify_disk_gib(free_disk_gib)

        if not isinstance(power_redundant, bool):
            unknowns.append(f"{label}: missing or non-boolean power_redundant={power_redundant!r}")
            continue
        if disk_status == "UNKNOWN":
            unknowns.append(f"{label}: missing or negative free_disk_gib={free_disk_gib!r}")
            continue
        if not isinstance(free_gpus, int) or isinstance(free_gpus, bool) or free_gpus < 0:
            unknowns.append(f"{label}: missing or invalid free_gpus={free_gpus!r}")
            continue

        host_blocked = False
        if not power_redundant:
            blockers.append(f"{label}: lost power redundancy (power_redundant=False)")
            host_blocked = True
        if disk_status == "CRITICAL":
            blockers.append(
                f"{label}: critical free_disk_gib={free_disk_gib} (< {CRITICAL_DISK_GIB} GiB)"
            )
            host_blocked = True

        if not host_blocked and free_gpus >= required_gpus:
            eligible_hosts.append(hostname)

    probe = bundle.get("inference_probe")
    if not isinstance(probe, dict) or probe.get("http_status") is None:
        unknowns.append("inference_probe: missing HTTP probe result")
    else:
        http_status = probe.get("http_status")
        body = probe.get("body")
        if http_status != 200:
            blockers.append(
                f"inference_probe: HTTP {http_status} (expected 200 with non-empty completion choices)"
            )
        elif not has_valid_completion(body):
            blockers.append(
                "inference_probe: HTTP 200 returned invalid or empty completion schema "
                "(missing choices[0].message.content)"
            )

    if not eligible_hosts:
        if not unknowns or blockers:
            blockers.append(
                f"placement: zero healthy hosts with free_gpus >= {required_gpus} on a single node"
            )

    if blockers:
        decision = "BLOCKED"
        exit_code = 1
    elif unknowns:
        decision = "UNKNOWN"
        exit_code = 1
    else:
        decision = "READY"
        exit_code = 0

    report = {
        "service": service,
        "decision": decision,
        "required_single_node_gpus": required_gpus,
        "eligible_hosts": eligible_hosts,
        "blockers": blockers,
        "unknowns": unknowns,
    }
    return report, exit_code


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        sys.stderr.write("Usage: python3 labs/m1/preview_readiness.py <evidence-json-path>\n")
        return 2

    evidence_path = Path(argv[1])
    try:
        raw_text = evidence_path.read_text(encoding="utf-8")
    except OSError as exc:
        sys.stderr.write(f"ERROR: cannot read evidence bundle '{evidence_path}': {exc.strerror}\n")
        return 2

    try:
        bundle = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        sys.stderr.write(
            f"ERROR: invalid JSON in '{evidence_path}' (line {exc.lineno}, column {exc.colno}): {exc.msg}\n"
        )
        return 2

    if not isinstance(bundle, dict) or not isinstance(bundle.get("hosts"), list):
        sys.stderr.write(
            f"ERROR: evidence bundle '{evidence_path}' must be a JSON object containing a 'hosts' list\n"
        )
        return 2

    try:
        report, exit_code = evaluate_bundle(bundle)
    except (ValueError, TypeError) as exc:
        sys.stderr.write(f"ERROR: evidence bundle '{evidence_path}' has an unusable field: {exc}\n")
        return 2
    sys.stdout.write(json.dumps(report, indent=2) + "\n")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
