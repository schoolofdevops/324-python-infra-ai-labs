import argparse
import json
import math
import sys

SLO_TARGET = 0.995
LATENCY_TARGET_MS = 800


def read_window(path):
    records = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    return records


def nearest_rank_p95(values):
    ordered = sorted(values)
    index = math.ceil(0.95 * len(ordered)) - 1
    return ordered[index]


def summarize(records):
    eligible = len(records)
    if eligible == 0:
        return {
            "status": "NO_DATA",
            "eligible": 0,
            "good": 0,
            "bad": 0,
            "availability_pct": None,
            "error_rate_pct": None,
            "budget_consumed_pct": None,
            "p95_ms": None,
            "latency_ok": None,
            "first_error_at": None,
        }
    good = sum(1 for r in records if r["status"] < 500)
    bad = eligible - good
    availability = good / eligible
    allowed_bad = eligible * (1 - SLO_TARGET)
    p95 = nearest_rank_p95([r["latency_ms"] for r in records])
    errors = [r["timestamp"] for r in records if r["status"] >= 500]
    return {
        "status": "MET" if availability >= SLO_TARGET else "BREACHED",
        "eligible": eligible,
        "good": good,
        "bad": bad,
        "availability_pct": round(availability * 100, 2),
        "error_rate_pct": round(bad / eligible * 100, 2),
        "budget_consumed_pct": round(bad / allowed_bad * 100, 1),
        "p95_ms": p95,
        "latency_ok": p95 < LATENCY_TARGET_MS,
        "first_error_at": errors[0] if errors else None,
    }


def load_summary(path):
    try:
        summary = summarize(read_window(path))
    except FileNotFoundError:
        print(f"FATAL: cannot read window file '{path}'", file=sys.stderr)
        sys.exit(2)
    except (ValueError, KeyError) as exc:
        print(f"FATAL: unparseable record in '{path}': {exc}", file=sys.stderr)
        sys.exit(2)
    summary["source"] = path
    return summary


def is_healthy(summary):
    return summary["status"] == "MET" and summary["latency_ok"]


def compare(baseline, incident, question):
    def delta(key):
        if baseline[key] is None or incident[key] is None:
            return None
        return round(incident[key] - baseline[key], 2)

    return {
        "slo_target_pct": round(SLO_TARGET * 100, 2),
        "latency_target_ms": LATENCY_TARGET_MS,
        "baseline": baseline,
        "incident": incident,
        "delta": {
            key: delta(key)
            for key in ("bad", "error_rate_pct", "p95_ms", "budget_consumed_pct")
        },
        "follow_up_question": question,
    }


def print_summary(summary):
    for key, value in summary.items():
        print(f"{key}: {value}")


def main():
    parser = argparse.ArgumentParser(description="Report request-log windows against the SLO.")
    parser.add_argument("window", nargs="?", help="one JSONL window to report on")
    parser.add_argument("--compare", nargs=2, metavar=("BASELINE", "INCIDENT"))
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--question", help="follow-up question stored in the comparison report")
    args = parser.parse_args()
    if bool(args.window) == bool(args.compare):
        parser.error("give one window file, or --compare BASELINE INCIDENT")

    if args.compare:
        baseline = load_summary(args.compare[0])
        incident = load_summary(args.compare[1])
        report = compare(baseline, incident, args.question)
        summaries = [baseline, incident]
    else:
        report = load_summary(args.window)
        summaries = [report]

    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    elif args.compare:
        for name in ("baseline", "incident"):
            print(f"[{name}]")
            print_summary(report[name])
        print("[delta]")
        print_summary(report["delta"])
        if args.question:
            print("[follow_up_question]")
            print(args.question)
    else:
        print_summary(report)

    sys.exit(0 if all(is_healthy(s) for s in summaries) else 1)


if __name__ == "__main__":
    main()
