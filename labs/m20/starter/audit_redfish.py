#!/usr/bin/env python3
"""Read-only Redfish rack health auditor over a recorded tree of BMC documents."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

MAX_AGE_SECONDS = 300
INLET_WARN_C = 30.0
MIN_HEALTHY_PSUS = 2
EVIDENCE_SCOPE = (
    "BMC out-of-band evidence only. It says nothing about the operating "
    "system, the GPU drivers or inference health."
)


def fail(message):
    """Print a message to stderr and stop with exit code 2 (unusable input)."""
    print(f"error: {message}", file=sys.stderr)
    sys.exit(2)


def parse_time(text):
    """Parse an ISO-8601 timestamp into UTC. A trailing Z is accepted; a naive time is rejected."""
    if not isinstance(text, str):
        raise ValueError("timestamp is missing")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        raise ValueError("timestamp has no timezone")
    return value.astimezone(timezone.utc)


def finding(resource, status, reason, source, observed_at):
    """One audit result. Every finding keeps its source document."""
    return {
        "resource": resource,
        "status": status,
        "reason": reason,
        "source": source,
        "observed_at": observed_at,
    }


def link(doc, key):
    """Return the @odata.id under doc[key], or None. Never raises on a missing key."""
    value = (doc or {}).get(key)
    if isinstance(value, dict):
        return value.get("@odata.id")
    return None


def load_doc(root, host, odata_id):
    """Load the recorded document for one @odata.id link. Returns (document, source)."""
    if not odata_id:
        return None, f"{host} (no link)"
    if ".." in odata_id.split("/"):
        fail(f"{host}: refusing unsafe link {odata_id}")
    source = f"{host}{odata_id}.json"
    path = root / host / (odata_id.lstrip("/") + ".json")
    if not path.is_file():
        fail(f"{source}: linked document not found")
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle), source
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{source}: cannot read ({exc})")


def walk_host(root, host):
    """TODO: follow the links system -> chassis -> power and thermal."""
    return {}


def check_freshness(readings, now):
    """TODO: return (problem, oldest_observed_at). problem is None when every reading is fresh."""
    return None, None


def check_power(host, power, now):
    """TODO: judge PSU redundancy and freshness. Return one finding."""
    return None


def check_thermal(host, thermal, now):
    """TODO: judge the inlet temperature and freshness. Return one finding."""
    return None


def render_text(report):
    """Plain text view of the report. Prints unanswered questions when the report has them."""
    for item in report["findings"]:
        print(f"{item['status']:<9}{item['resource']:<22}{item['reason']}")
    counts = " ".join(f"{k}={v}" for k, v in sorted(report["summary"].items()))
    print(f"summary: {counts}")
    for question in report.get("unanswered_questions", []):
        print(f"question: {question}")
    print(f"scope: {report['evidence_scope']}")


def main():
    parser = argparse.ArgumentParser(description="Audit recorded Redfish trees (read-only).")
    parser.add_argument("--root", default="labs/m20/fixtures/redfish", help="folder with one sub-folder per host")
    parser.add_argument("--now", help="audit time, ISO-8601 with a timezone (default: the clock)")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    try:
        now = parse_time(args.now) if args.now else datetime.now(timezone.utc)
    except ValueError as exc:
        fail(f"--now: {exc}")
    root = Path(args.root)
    if not root.is_dir():
        fail(f"{root}: not a folder")

    findings = []
    for host in sorted(p.name for p in root.iterdir() if p.is_dir()):
        docs = walk_host(root, host)
        print(f"walked {host}: {len(docs)} documents", file=sys.stderr)
        for check, key in ((check_power, "power"), (check_thermal, "thermal")):
            result = check(host, docs.get(key), now)
            if result:
                findings.append(result)
    if not findings:
        fail("no findings produced: an audit that checks nothing must not exit 0")

    findings.sort(key=lambda item: item["resource"])
    summary = {}
    for item in findings:
        summary[item["status"]] = summary.get(item["status"], 0) + 1
    report = {
        "audit_time": now.isoformat(),
        "evidence_scope": EVIDENCE_SCOPE,
        "findings": findings,
        "summary": summary,
    }
    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        render_text(report)
    sys.exit(0 if all(item["status"] == "OK" for item in findings) else 1)


if __name__ == "__main__":
    main()
