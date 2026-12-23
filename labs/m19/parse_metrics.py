import re
import sys

SAMPLE = re.compile(r"^([A-Za-z_:][A-Za-z0-9_:]*)(?:\{(.*)\})?\s+(\S+)(?:\s+\d+)?$")
LABEL = re.compile(r'(\w+)="([^"]*)"')


def parse_scrape(text):
    samples = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = SAMPLE.match(line)
        if match is None:
            continue
        name, label_text, value = match.groups()
        samples.append((name, dict(LABEL.findall(label_text or "")), float(value)))
    return samples


def slo_gauges(samples, service):
    total = good = None
    fast = None
    for name, labels, value in samples:
        if labels.get("service") != service:
            continue
        if name == "http_requests_total":
            total = (total or 0) + value
            if not labels.get("code", "").startswith("5"):
                good = (good or 0) + value
        elif name == "http_request_duration_seconds_bucket" and labels.get("le") == "0.8":
            fast = value
    lines = []
    if total:
        lines.append(("slo_eligible_requests", total))
        lines.append(("slo_good_requests", good or 0))
        lines.append(("slo_availability_ratio", round((good or 0) / total, 4)))
        if fast is not None:
            lines.append(("slo_fast_request_ratio", round(fast / total, 4)))
    return lines


def main():
    if len(sys.argv) != 2:
        print("usage: parse_metrics.py <scrape.txt>", file=sys.stderr)
        sys.exit(2)
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            samples = parse_scrape(f.read())
    except FileNotFoundError:
        print(f"FATAL: cannot read scrape file '{sys.argv[1]}'", file=sys.stderr)
        sys.exit(2)
    gauges = slo_gauges(samples, "support-llm")
    if not gauges:
        print("NO_DATA: no requests counted for support-llm", file=sys.stderr)
        sys.exit(1)
    for name, value in gauges:
        print(f"# TYPE {name} gauge")
        print(f'{name}{{service="support-llm"}} {value:g}')
    print("# EOF")


if __name__ == "__main__":
    main()
