"""Stream rotated gateway logs and count ERROR events inside a UTC window."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

LOG_DIR = Path("labs/m8/work/logs")

# One log line: a timestamp with an offset, then everything else.
LINE_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2}))\s+"
    r"(?P<rest>.*)$"
)


def write_summary(path, summary):
    """Write the summary as JSON. JSON gets its full treatment in the next module."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, sort_keys=True)
        handle.write("\n")


def main():
    sample = LOG_DIR / "gateway-2.log"
    with open(sample, encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            match = LINE_RE.match(line.rstrip("\n"))
            if match is None:
                print(f"{sample.name}:{line_number} MALFORMED")
            else:
                print(f"{sample.name}:{line_number} ts={match.group('ts')} rest={match.group('rest')}")


if __name__ == "__main__":
    main()
