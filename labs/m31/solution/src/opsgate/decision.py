"""The release decision: the hand-written core of opsgate release-check."""

from __future__ import annotations

from typing import Any

from opsgate.adapters import Evidence, Finding


def host_of(finding: Finding) -> str:
    """'gpu-host-01/GPU-011' belongs to host 'gpu-host-01'."""
    return finding.resource.split("/")[0]


def evaluate_release(evidence: Evidence) -> dict[str, Any]:
    blockers = [f for f in evidence.findings if f.status == "CRITICAL"]
    unknowns = [f for f in evidence.findings if f.status == "UNKNOWN"]
    warnings = [f for f in evidence.findings if f.status == "WARN"]

    # A node can take the model only if it has two free whole GPUs and nothing against it.
    flagged = {host_of(f) for f in blockers + unknowns}
    eligible = [h for h, n in evidence.free_gpus.items() if n >= 2 and h not in flagged]

    # Name a placement blocker only when nothing else already explains the gap.
    if not eligible and not blockers and not unknowns:
        counts = ", ".join(f"{h}={n}" for h, n in evidence.free_gpus.items())
        blockers.append(
            Finding(
                resource="fleet",
                status="CRITICAL",
                reason=f"no node has two free whole GPUs (free per node: {counts})",
                source="gpu",
                observed_at=evidence.as_of,
                next_check="free two GPUs on one node or add capacity",
            )
        )

    # BLOCKED beats UNKNOWN. Both stop the release.
    if blockers:
        decision = "BLOCKED"
    elif unknowns:
        decision = "UNKNOWN"
    else:
        decision = "READY"

    return {
        "decision": decision,
        "exit_code": 0 if decision == "READY" else 1,
        "as_of": evidence.as_of,
        "blockers": [f.as_dict() for f in blockers],
        "unknowns": [f.as_dict() for f in unknowns],
        "warnings": [f.as_dict() for f in warnings],
        "free_gpus": evidence.free_gpus,
    }
