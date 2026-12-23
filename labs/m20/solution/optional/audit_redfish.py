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
        return None, source
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle), source
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{source}: cannot read ({exc})")


def walk_host(root, host):
    """Follow the links system -> chassis -> power and thermal."""
    system = load_doc(root, host, "/redfish/v1/Systems/1")
    chassis_links = (system[0].get("Links") or {}).get("Chassis") or [{}]
    chassis = load_doc(root, host, chassis_links[0].get("@odata.id"))
    return {
        "system": system,
        "chassis": chassis,
        "power": load_doc(root, host, link(chassis[0], "Power")),
        "thermal": load_doc(root, host, link(chassis[0], "Thermal")),
    }


def check_freshness(readings, now):
    """Return (problem, oldest). problem is None when every reading is fresh."""
    oldest = None
    for reading in readings:
        try:
            stamp = parse_time(reading.get("observed_at"))
        except ValueError as exc:
            return f"unusable timestamp: {exc}", None
        if oldest is None or stamp < oldest:
            oldest = stamp
        age = (now - stamp).total_seconds()
        if age < 0:
            return f"reading is {-age:.0f}s in the future", oldest.isoformat()
        if age > MAX_AGE_SECONDS:
            return f"reading is {age:.0f}s old, limit is {MAX_AGE_SECONDS}s", oldest.isoformat()
    return None, oldest.isoformat()


def check_power(host, power, now):
    """Judge PSU redundancy (N+1) and freshness. Return one finding."""
    doc, source = power
    resource = f"{host}/power"
    if doc is None:
        return finding(resource, "UNKNOWN", f"power document not available ({source})", source, None)
    supplies = doc.get("PowerSupplies") or []
    if not supplies:
        return finding(resource, "UNKNOWN", "no power supplies listed", source, None)
    problem, observed = check_freshness(supplies, now)
    if problem:
        return finding(resource, "UNKNOWN", problem, source, observed)
    healthy = [s for s in supplies if (s.get("Status") or {}).get("Health") == "OK"]
    reason = f"{len(healthy)} of {len(supplies)} power supplies OK"
    if len(healthy) < MIN_HEALTHY_PSUS:
        return finding(resource, "CRITICAL", f"{reason}, redundancy lost", source, observed)
    return finding(resource, "OK", reason, source, observed)


def check_thermal(host, thermal, now):
    """Judge the inlet temperature and freshness. Return one finding."""
    doc, source = thermal
    resource = f"{host}/thermal"
    if doc is None:
        return finding(resource, "UNKNOWN", f"thermal document not available ({source})", source, None)
    inlets = [t for t in doc.get("Temperatures") or [] if t.get("Name") == "Inlet"]
    values = [t.get("ReadingCelsius") for t in inlets]
    if not inlets or any(not isinstance(v, (int, float)) for v in values):
        return finding(resource, "UNKNOWN", "no usable inlet reading", source, None)
    problem, observed = check_freshness(inlets, now)
    if problem:
        return finding(resource, "UNKNOWN", problem, source, observed)
    hottest = max(values)
    if hottest >= INLET_WARN_C:
        return finding(resource, "WARN", f"inlet {hottest:.1f}C at or above {INLET_WARN_C:.1f}C", source, observed)
    return finding(resource, "OK", f"inlet {hottest:.1f}C below {INLET_WARN_C:.1f}C", source, observed)


QUESTIONS = {
    "power": "Is power redundancy intact on {host}?",
    "thermal": "Is the inlet temperature on {host} inside policy?",
}


def unanswered_questions(findings):
    """One question per UNKNOWN finding, with the evidence that is missing."""
    questions = []
    for item in findings:
        if item["status"] != "UNKNOWN":
            continue
        host, kind = item["resource"].split("/")
        ask = QUESTIONS[kind].format(host=host)
        questions.append(f"{ask} Missing evidence: {item['reason']}")
    return sorted(questions)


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
        "unanswered_questions": unanswered_questions(findings),
    }
    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        render_text(report)
    sys.exit(0 if all(item["status"] == "OK" for item in findings) else 1)


if __name__ == "__main__":
    main()
