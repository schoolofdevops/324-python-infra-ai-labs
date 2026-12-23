"""Stream rotated gateway logs and count ERROR events inside a UTC window."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

LOG_DIR = Path("labs/m8/work/logs")
SUMMARY_PATH = Path("labs/m8/work/out/summary.json")

START_UTC = datetime(2026, 5, 10, 12, 5, 0, tzinfo=timezone.utc)
END_UTC = datetime(2026, 5, 10, 12, 25, 0, tzinfo=timezone.utc)

# One log line: a timestamp with an offset, a level, a service, a message.
LINE_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2}))\s+"
    r"(?P<level>[A-Z]+)\s+(?P<service>\S+)\s+(?P<msg>.*)$"
)


def to_utc(ts_text):
    """Turn an ISO-8601 timestamp with an offset into an aware UTC datetime."""
    if ts_text.endswith("Z"):
        ts_text = ts_text[:-1] + "+00:00"
    return datetime.fromisoformat(ts_text).astimezone(timezone.utc)


def iter_log_lines(paths):
    """Yield (file name, line number, text) one line at a time."""
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                yield path.name, line_number, line.rstrip("\n")


def write_summary(path, summary):
    """Write the summary as JSON. JSON gets its full treatment in the next module."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, sort_keys=True)
        handle.write("\n")


def main():
    paths = sorted(LOG_DIR.glob("*.log"))
    lines_read = 0
    errors_in_window = 0
    malformed_lines = []
    for file_name, line_number, line in iter_log_lines(paths):
        if not line.strip():
            continue
        lines_read += 1
        match = LINE_RE.match(line)
        if match is None:
            malformed_lines.append(f"{file_name}:{line_number}")
            continue
        event_utc = to_utc(match.group("ts"))
        if match.group("level") == "ERROR" and START_UTC <= event_utc <= END_UTC:
            errors_in_window += 1

    summary = {
        "files_scanned": len(paths),
        "lines_read": lines_read,
        "errors_in_window": errors_in_window,
        "malformed_count": len(malformed_lines),
        "malformed_lines": malformed_lines,
        "window_start_utc": START_UTC.isoformat(),
        "window_end_utc": END_UTC.isoformat(),
    }
    print(f"files scanned    : {summary['files_scanned']}")
    print(f"lines read       : {summary['lines_read']}")
    print(f"errors in window : {summary['errors_in_window']}")
    print(f"malformed lines  : {summary['malformed_count']} {malformed_lines}")
    write_summary(SUMMARY_PATH, summary)
    print(f"summary written  : {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
