"""Write the portfolio index table into README.md, between two marker comments."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

START = "<!-- portfolio:start -->"
END = "<!-- portfolio:end -->"


def build_table(projects: list[dict[str, object]]) -> str:
    rows = [
        "| # | Project | What it proves | Command | Checks |",
        "|---|---|---|---|---|",
    ]
    for p in projects:
        result = p["checks_result"] or "not recorded yet"
        rows.append(
            f"| {p['project']} | {p['name']} | {p['proves']} | `{p['command']}` | {result} |"
        )
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write the project index into a README")
    parser.add_argument("--data", type=Path, default=Path("portfolio.json"))
    parser.add_argument("--readme", type=Path, default=Path("README.md"))
    args = parser.parse_args(argv)
    try:
        projects = json.loads(args.data.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"error: cannot read {args.data}: {exc}", file=sys.stderr)
        return 2
    readme = args.readme.read_text(encoding="utf-8") if args.readme.exists() else ""
    block = f"{START}\n{build_table(projects)}\n{END}"
    if START in readme and END in readme:
        head, rest = readme.split(START, 1)
        tail = rest.split(END, 1)[1]
        readme = head + block + tail
    else:
        readme = readme.rstrip("\n") + f"\n\n## Portfolio\n\n{block}\n"
    args.readme.write_text(readme, encoding="utf-8")
    recorded = sum(1 for p in projects if p["checks_result"])
    print(f"wrote {len(projects)} projects ({recorded} with a recorded result) to {args.readme}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
