"""Evidence adapters for the release readiness CLI.

Supplied with the starter. Each adapter reads one kind of evidence and returns findings
in the shared shape, so the decision logic never parses raw files:

    inventory_hosts   asset inventory (project 3)
    redfish_findings  Redfish hardware readings (project 11)
    preflight_findings  host preflight results (project 4)
    gpu_findings      scheduler + nvidia-smi GPU placement (project 12)
    inference_findings  inference smoke probe, validated with Pydantic v2 (project 13)

Rules every adapter follows:
  * Missing, null, malformed, future-dated or stale (older than 300 s) evidence is UNKNOWN.
  * A real zero is data. Zero free GPUs is a count, not UNKNOWN.
  * A section that is missing or unreadable raises EvidenceError (the CLI exits 2).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError, field_validator

MAX_AGE_SECONDS = 300
FREE_GPU_MAX_USED_MIB = 4 * 1024
REQUIRED_SECTIONS = ("as_of", "inventory", "redfish", "preflight", "gpu", "inference")


class EvidenceError(Exception):
    """The evidence cannot be read. Never treated as passing."""


@dataclass(frozen=True)
class Finding:
    resource: str
    status: str  # OK, WARN, CRITICAL or UNKNOWN
    reason: str
    source: str
    observed_at: str | None
    next_check: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Evidence:
    as_of: str
    findings: list[Finding]
    free_gpus: dict[str, int]  # host -> confirmed free whole GPUs


# ---------- loading ----------


def load_evidence(path: Path) -> dict[str, Any]:
    try:
        bundle = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise EvidenceError(f"cannot read evidence file {path}: {exc.strerror}") from exc
    except ValueError as exc:
        raise EvidenceError(f"evidence file {path} is not valid JSON: {exc}") from exc
    if not isinstance(bundle, dict):
        raise EvidenceError("evidence must be a JSON object")
    for section in REQUIRED_SECTIONS:
        if bundle.get(section) is None:
            raise EvidenceError(f"evidence is missing the '{section}' section")
    for section in ("inventory", "redfish", "preflight"):
        _rows(bundle, section)
    if not isinstance(bundle["gpu"], dict):
        raise EvidenceError("'gpu' section must be an object")
    for part in ("scheduler", "nvidia_smi"):
        if not isinstance(bundle["gpu"].get(part), list):
            raise EvidenceError(f"'gpu.{part}' must be a list")
    if not isinstance(bundle["inference"], dict):
        raise EvidenceError("'inference' section must be an object")
    return bundle


def _rows(bundle: dict[str, Any], section: str) -> list[dict[str, Any]]:
    rows = bundle[section]
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise EvidenceError(f"'{section}' must be a list of objects")
    return rows


def parse_time(value: object) -> datetime | None:
    """ISO-8601 with a timezone, in UTC. Naive or malformed values return None."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def stale_reason(observed_at: object, now: datetime) -> str | None:
    """None when the reading is fresh (0 <= age <= 300 s); otherwise why it is not."""
    observed = parse_time(observed_at)
    if observed is None:
        return "timestamp missing or malformed"
    age = (now - observed).total_seconds()
    if age < 0:
        return f"timestamp is {-age:.0f} s in the future"
    if age > MAX_AGE_SECONDS:
        return f"reading is {age:.0f} s old (limit {MAX_AGE_SECONDS} s)"
    return None


def _stamp(value: object) -> str | None:
    return value if isinstance(value, str) else None


# ---------- inventory ----------


def inventory_hosts(bundle: dict[str, Any]) -> tuple[list[str], list[Finding]]:
    """GPU hosts named by the inventory, plus findings for contradictory rows."""
    findings: list[Finding] = []
    hosts: list[str] = []
    serial_owner: dict[str, str] = {}
    for i, row in enumerate(_rows(bundle, "inventory")):
        name = row.get("hostname")
        source = f"inventory[{i}]"
        if not isinstance(name, str) or not name:
            findings.append(
                Finding(
                    "inventory",
                    "UNKNOWN",
                    "row has no hostname",
                    source,
                    None,
                    "fix the inventory row",
                )
            )
            continue
        serial = row.get("serial")
        if not serial:
            findings.append(
                Finding(
                    name,
                    "UNKNOWN",
                    "inventory row has no serial",
                    source,
                    None,
                    "record the serial",
                )
            )
        elif serial in serial_owner and serial_owner[serial] != name:
            findings.append(
                Finding(
                    name,
                    "UNKNOWN",
                    f"serial {serial} is also recorded for {serial_owner[serial]}",
                    source,
                    None,
                    "check which chassis owns this serial",
                )
            )
        else:
            serial_owner[serial] = name
        if row.get("role") == "gpu":
            hosts.append(name)
    return sorted(set(hosts)), findings


# ---------- Redfish ----------


def redfish_findings(bundle: dict[str, Any], now: datetime, hosts: list[str]) -> list[Finding]:
    rows = _rows(bundle, "redfish")
    by_host = {r.get("hostname"): (i, r) for i, r in enumerate(rows)}
    findings: list[Finding] = []
    for host in hosts:
        if host not in by_host:
            findings.append(
                Finding(
                    host,
                    "UNKNOWN",
                    "no Redfish reading for this host",
                    "redfish",
                    None,
                    "poll the BMC for this host",
                )
            )
            continue
        i, row = by_host[host]
        source = f"redfish[{i}]"
        observed = _stamp(row.get("observed_at"))
        why = stale_reason(observed, now)
        redundant = row.get("power_redundant")
        if why is not None:
            findings.append(
                Finding(
                    host,
                    "UNKNOWN",
                    f"Redfish {why}",
                    source,
                    observed,
                    "re-poll the BMC",
                )
            )
        elif redundant is None:
            findings.append(
                Finding(
                    host,
                    "UNKNOWN",
                    "PSU redundancy not reported",
                    source,
                    observed,
                    "re-poll the BMC",
                )
            )
        elif redundant is False:
            findings.append(
                Finding(
                    host,
                    "CRITICAL",
                    "PSU redundancy lost",
                    source,
                    observed,
                    "replace or reseat the failed PSU",
                )
            )
        else:
            findings.append(Finding(host, "OK", "PSU redundancy intact", source, observed, "none"))
    return findings


# ---------- preflight ----------


def preflight_findings(bundle: dict[str, Any], now: datetime, hosts: list[str]) -> list[Finding]:
    rows = _rows(bundle, "preflight")
    by_host = {r.get("hostname"): (i, r) for i, r in enumerate(rows)}
    findings: list[Finding] = []
    for host in hosts:
        if host not in by_host:
            findings.append(
                Finding(
                    host,
                    "UNKNOWN",
                    "no preflight result for this host",
                    "preflight",
                    None,
                    "run opsgate preflight",
                )
            )
            continue
        i, row = by_host[host]
        source = f"preflight[{i}]"
        checked = _stamp(row.get("checked_at"))
        why = stale_reason(checked, now)
        free = row.get("free_disk_gib")
        if why is not None:
            findings.append(
                Finding(
                    host,
                    "UNKNOWN",
                    f"preflight {why}",
                    source,
                    checked,
                    "re-run opsgate preflight",
                )
            )
        elif isinstance(free, bool) or not isinstance(free, (int, float)) or free < 0:
            findings.append(
                Finding(
                    host,
                    "UNKNOWN",
                    "free disk not reported",
                    source,
                    checked,
                    "re-run opsgate preflight",
                )
            )
        elif free < 10.0:
            findings.append(
                Finding(
                    host,
                    "CRITICAL",
                    f"free disk {free:g} GiB is below 10 GiB",
                    source,
                    checked,
                    "free disk space",
                )
            )
        elif free < 25.0:
            findings.append(
                Finding(
                    host,
                    "WARN",
                    f"free disk {free:g} GiB is below 25 GiB",
                    source,
                    checked,
                    "plan a disk cleanup",
                )
            )
        else:
            findings.append(Finding(host, "OK", f"free disk {free:g} GiB", source, checked, "none"))
    return findings


# ---------- GPU placement ----------


def gpu_findings(
    bundle: dict[str, Any], now: datetime, hosts: list[str]
) -> tuple[list[Finding], dict[str, int]]:
    scheduler = bundle["gpu"]["scheduler"]
    smi = {
        r.get("uuid"): (i, r)
        for i, r in enumerate(bundle["gpu"]["nvidia_smi"])
        if isinstance(r, dict)
    }
    free: dict[str, int] = {host: 0 for host in hosts}
    findings: list[Finding] = []
    for i, row in enumerate(scheduler):
        if not isinstance(row, dict):
            raise EvidenceError("'gpu.scheduler' must be a list of objects")
        host, uuid = row.get("hostname"), row.get("gpu_uuid")
        resource = f"{host}/{uuid}"
        source = f"gpu.scheduler[{i}]"
        if host not in free:
            findings.append(
                Finding(
                    resource,
                    "UNKNOWN",
                    "scheduler lists a host the inventory does not",
                    source,
                    None,
                    "reconcile inventory",
                )
            )
            continue
        if row.get("allocated") is not False:
            continue  # allocated (or unclear) GPUs are not placement candidates
        if uuid not in smi:
            findings.append(
                Finding(
                    resource,
                    "UNKNOWN",
                    "no nvidia-smi reading for this GPU",
                    source,
                    None,
                    "re-run nvidia-smi",
                )
            )
            continue
        j, reading = smi[uuid]
        source = f"gpu.nvidia_smi[{j}]"
        observed = _stamp(reading.get("observed_at"))
        used = reading.get("memory_used_mib")
        why = stale_reason(observed, now)
        if why is not None:
            findings.append(
                Finding(
                    resource,
                    "UNKNOWN",
                    f"nvidia-smi {why}",
                    source,
                    observed,
                    "re-run nvidia-smi",
                )
            )
        elif isinstance(used, bool) or not isinstance(used, (int, float)) or used < 0:
            findings.append(
                Finding(
                    resource,
                    "UNKNOWN",
                    "memory.used not reported",
                    source,
                    observed,
                    "re-run nvidia-smi",
                )
            )
        elif used > FREE_GPU_MAX_USED_MIB:
            findings.append(
                Finding(
                    resource,
                    "UNKNOWN",
                    f"scheduler says free but memory.used is {used:g} MiB",
                    source,
                    observed,
                    "find the process holding GPU memory",
                )
            )
        else:
            free[str(host)] += 1
            findings.append(Finding(resource, "OK", "free whole GPU", source, observed, "none"))
    return findings, free


# ---------- inference probe ----------


class _Message(BaseModel):
    content: str = Field(min_length=1)

    @field_validator("content")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("content is blank")
        return value


class _Choice(BaseModel):
    message: _Message


class InferenceResponse(BaseModel):
    """Valid only with non-empty choices[0].message.content."""

    choices: list[_Choice] = Field(min_length=1)


def inference_findings(bundle: dict[str, Any], now: datetime) -> list[Finding]:
    probe = bundle["inference"]
    resource = str(probe.get("endpoint") or "inference-endpoint")
    observed = _stamp(probe.get("observed_at"))
    source = "inference"
    status = probe.get("http_status")
    why = stale_reason(observed, now)
    if why is not None:
        return [
            Finding(
                resource,
                "UNKNOWN",
                f"probe {why}",
                source,
                observed,
                "re-run the smoke test",
            )
        ]
    if isinstance(status, bool) or not isinstance(status, int):
        return [
            Finding(
                resource,
                "UNKNOWN",
                "probe has no HTTP status",
                source,
                observed,
                "re-run the smoke test",
            )
        ]
    if status != 200:
        return [
            Finding(
                resource,
                "CRITICAL",
                f"endpoint returned HTTP {status}",
                source,
                observed,
                "check the serving pods",
            )
        ]
    try:
        InferenceResponse.model_validate_json(str(probe.get("body") or ""))
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(p) for p in first["loc"]) or "body"
        return [
            Finding(
                resource,
                "CRITICAL",
                f"HTTP 200 but the body failed validation at {where}",
                source,
                observed,
                "check the model server response format",
            )
        ]
    return [
        Finding(
            resource,
            "OK",
            "HTTP 200 with a valid response body",
            source,
            observed,
            "none",
        )
    ]


# ---------- all adapters together ----------


def collect(bundle: dict[str, Any]) -> Evidence:
    now = parse_time(bundle.get("as_of"))
    if now is None:
        raise EvidenceError("'as_of' must be an ISO-8601 timestamp with a timezone")
    hosts, findings = inventory_hosts(bundle)
    findings += redfish_findings(bundle, now, hosts)
    findings += preflight_findings(bundle, now, hosts)
    gpu, free = gpu_findings(bundle, now, hosts)
    findings += gpu
    findings += inference_findings(bundle, now)
    findings.sort(key=lambda f: (f.resource, f.source))
    return Evidence(as_of=now.isoformat(), findings=findings, free_gpus=dict(sorted(free.items())))


def main(argv: list[str] | None = None) -> int:
    """Print the findings for one evidence file: python -m opsgate.adapters FILE"""
    import sys

    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m opsgate.adapters EVIDENCE.json", file=sys.stderr)
        return 2
    try:
        evidence = collect(load_evidence(Path(args[0])))
    except EvidenceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"as_of {evidence.as_of}")
    print(f"free whole GPUs per host: {evidence.free_gpus}")
    for f in evidence.findings:
        print(f"{f.status:<8} {f.resource:<28} {f.reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
