"""Cross-check the asset register (CSV), the discovery dump (JSON) and the rack policy (YAML)."""
import csv
import json
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
OUT_PATH = HERE / "out" / "audit.json"


def fail(message):
    """Unreadable input is not a finding. Say why on stderr and stop with exit code 2."""
    print(f"error: {message}", file=sys.stderr)
    sys.exit(2)


def require_file(path):
    if not path.is_file():
        fail(f"{path.name} not found")
    return path


def finding(resource, status, reason, source):
    """One audit result. The source says exactly where to look."""
    return {
        "resource": resource,
        "status": status,
        "reason": reason,
        "source": source,
        "observed_at": None,
    }


def load_assets():
    """Read assets.csv. Every CSV value is text until you convert it."""
    path = require_file(HERE / "assets.csv")
    rows = []
    with path.open(newline="", encoding="utf-8") as handle:
        for row_number, row in enumerate(csv.DictReader(handle), start=2):
            row["disk_gib"] = int(row["disk_mib"]) / 1024
            row["source"] = f"assets.csv:{row_number}"
            rows.append(row)
    return rows


def load_discovered():
    """Read discovered.json. JSON keeps numbers, true/false and null as real types."""
    path = require_file(HERE / "discovered.json")
    with path.open(encoding="utf-8") as handle:
        records = json.load(handle)
    for index, record in enumerate(records):
        record["source"] = f"discovered.json[{index}]"
    return records


def load_policy():
    """Read rack-policy.yaml. An empty YAML file loads as None, not as an empty dict."""
    path = require_file(HERE / "rack-policy.yaml")
    with path.open(encoding="utf-8") as handle:
        policy = yaml.safe_load(handle)
    if policy is None:
        fail("rack-policy.yaml is empty")
    return policy["racks"]


def first_by_serial(assets):
    """The first register row for each serial. Later rows with the same serial are duplicates."""
    first = {}
    for asset in assets:
        first.setdefault(asset["serial"], asset)
    return first


def find_missing_and_unexpected(assets, discovered):
    findings = []
    discovered_serials = {record["serial"] for record in discovered}
    asset_serials = {asset["serial"] for asset in assets}
    for asset in assets:
        if asset["serial"] not in discovered_serials:
            findings.append(finding(
                asset["hostname"], "CRITICAL",
                f"{asset['serial']} is in the register but was not discovered",
                asset["source"],
            ))
    for record in discovered:
        if record["serial"] not in asset_serials:
            findings.append(finding(
                record["hostname"], "CRITICAL",
                f"{record['serial']} was discovered but is not in the register",
                record["source"],
            ))
    return findings


def find_duplicates(assets):
    findings = []
    first_seen = {}
    for asset in assets:
        serial = asset["serial"]
        if serial in first_seen:
            findings.append(finding(
                asset["hostname"], "CRITICAL",
                f"duplicate serial {serial}, first seen at {first_seen[serial]}",
                asset["source"],
            ))
        else:
            first_seen[serial] = asset["source"]
    return findings


def compare_sources(assets, discovered):
    findings = []
    registered = first_by_serial(assets)
    for record in discovered:
        asset = registered.get(record["serial"])
        if asset is None:
            continue
        both = f"{asset['source']} vs {record['source']}"
        if asset["rack"] != record["rack"]:
            findings.append(finding(
                asset["hostname"], "WARN",
                f"rack is {asset['rack']} in the register but {record['rack']} in discovery",
                both,
            ))
        if asset["disk_gib"] != record["total_disk_gib"]:
            findings.append(finding(
                asset["hostname"], "WARN",
                f"disk is {asset['disk_gib']:.1f} GiB in the register but "
                f"{record['total_disk_gib']:.1f} GiB in discovery",
                both,
            ))
    return findings


def check_policy(assets, discovered, racks):
    findings = []
    counts = {}
    for asset in first_by_serial(assets).values():
        rule = racks.get(asset["rack"])
        if rule is None:
            findings.append(finding(
                asset["hostname"], "UNKNOWN",
                f"rack {asset['rack']} has no entry in the policy",
                asset["source"],
            ))
            continue
        counts[asset["rack"]] = counts.get(asset["rack"], 0) + 1
        if asset["model"] not in rule["allowed_models"]:
            findings.append(finding(
                asset["hostname"], "CRITICAL",
                f"model {asset['model']} is not allowed in {asset['rack']}",
                asset["source"],
            ))
    for rack, count in sorted(counts.items()):
        if count > racks[rack]["max_hosts"]:
            findings.append(finding(
                rack, "CRITICAL",
                f"{count} hosts registered, policy allows {racks[rack]['max_hosts']}",
                f"rack-policy.yaml:{rack}",
            ))
    for record in discovered:
        rule = racks.get(record["rack"])
        if rule and rule["require_power_redundant"] and record["power_redundant"] is not True:
            findings.append(finding(
                record["hostname"], "CRITICAL",
                f"rack {record['rack']} requires redundant power, discovery says {record['power_redundant']}",
                record["source"],
            ))
    return findings


def write_report(findings):
    report = {
        "finding_count": len(findings),
        "findings": findings,
        "sources": ["assets.csv", "discovered.json", "rack-policy.yaml"],
    }
    OUT_PATH.parent.mkdir(exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")


def main():
    assets = load_assets()
    discovered = load_discovered()
    racks = load_policy()

    findings = []
    findings += find_missing_and_unexpected(assets, discovered)
    findings += find_duplicates(assets)
    findings += compare_sources(assets, discovered)
    findings += check_policy(assets, discovered, racks)
    findings.sort(key=lambda item: (item["resource"], item["reason"]))

    for item in findings:
        print(f"{item['status']:<8} {item['source']}  {item['resource']}: {item['reason']}")
    print(f"findings: {len(findings)}")

    write_report(findings)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
