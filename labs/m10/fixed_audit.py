import csv
import sys
from pathlib import Path


class InventoryRowError(ValueError):
    """One inventory row cannot be trusted."""


def parse_row(row):
    try:
        row["free_gpus"] = int(row["free_gpus"])
    except (TypeError, ValueError) as exc:
        raise InventoryRowError(f"free_gpus is {row['free_gpus']!r}") from exc
    return row


def run_audit(file_path):
    try:
        text = Path(file_path).read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"FATAL: missing inventory file '{file_path}'", file=sys.stderr)
        sys.exit(2)

    hosts = []
    quarantined = 0
    reader = csv.DictReader(text.splitlines())
    for row in reader:
        try:
            host = parse_row(row)
        except InventoryRowError as err:
            quarantined += 1
            print(f"WARN: quarantined line {reader.line_num} ({row['hostname']}): {err}", file=sys.stderr)
        else:
            hosts.append(host)

    print(f"Loaded {len(hosts)} hosts.")
    if quarantined:
        print(f"STATUS: INCOMPLETE (rows quarantined: {quarantined})")
        return 1
    print("STATUS: COMPLETE")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: fixed_audit.py <inventory.csv>", file=sys.stderr)
        sys.exit(2)
    sys.exit(run_audit(sys.argv[1]))
