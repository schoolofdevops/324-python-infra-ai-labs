import json
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class HostRecord:
    hostname: str
    rack: str
    serial: str
    free_disk_gib: float | None
    total_disk_gib: float | None
    power_redundant: bool | None
    telemetry_age_seconds: int | None
    free_gpus: int


def parse_inventory(raw_data: list[dict]) -> list[HostRecord]:
    return [HostRecord(**item) for item in raw_data]


def load_inventory(path: str) -> list[HostRecord]:
    with open(path, "r", encoding="utf-8") as f:
        return parse_inventory(json.load(f))


def main(path: str) -> int:
    try:
        hosts = load_inventory(path)
    except FileNotFoundError:
        print(f"Inventory file not found: {path}", file=sys.stderr)
        return 1
    print(f"Loaded {len(hosts)} hosts.")
    print(f"First host is: {hosts[0].hostname} in {hosts[0].rack}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main("labs/m11/inventory.json"))
