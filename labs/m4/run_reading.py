"""Inject synthetic sensor readings into a top-level M4 disk classifier script."""

import argparse
import ast
import math
from pathlib import Path
import re
import sys


def parse_reading(raw: str) -> int | float | None:
    if raw == "None":
        return None
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    try:
        val = float(raw)
    except ValueError:
        sys.stderr.write(f"ERROR: invalid free_disk_gib reading {raw!r} (expected number or None)\n")
        sys.exit(2)
    if not math.isfinite(val):
        sys.stderr.write(f"ERROR: non-finite free_disk_gib reading {raw!r}\n")
        sys.exit(2)
    return val


def parse_bool_flag(raw: str, flag_name: str) -> bool:
    lowered = raw.strip().lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    sys.stderr.write(f"ERROR: invalid {flag_name} value {raw!r} (expected true or false)\n")
    sys.exit(2)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a top-level disk classifier script with an injected sensor reading."
    )
    parser.add_argument("script", help="Path to target Python script")
    parser.add_argument("free_disk_gib", help="Numeric free GiB reading (e.g. 0, 9.9, 25.0, -1) or None")
    parser.add_argument("--maintenance", choices=["true", "false", "True", "False"], default=None)
    parser.add_argument("--read-only", dest="read_only", choices=["true", "false", "True", "False"], default=None)
    args = parser.parse_args()

    script_path = Path(args.script)
    if not script_path.is_file():
        sys.stderr.write(f"ERROR: script not found: {script_path}\n")
        sys.exit(2)

    gib_value = parse_reading(args.free_disk_gib)
    maint_value = parse_bool_flag(args.maintenance, "--maintenance") if args.maintenance is not None else None
    ro_value = parse_bool_flag(args.read_only, "--read-only") if args.read_only is not None else None

    source = script_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(script_path))

    overrides: dict[str, int | float | bool | None] = {"free_disk_gib": gib_value}
    if maint_value is not None:
        overrides["in_maintenance"] = maint_value
    if ro_value is not None:
        overrides["is_read_only"] = ro_value

    replaced: set[str] = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            target_name = stmt.targets[0].id
            if target_name in overrides:
                stmt.value = ast.Constant(value=overrides[target_name])
                replaced.add(target_name)
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            target_name = stmt.target.id
            if target_name in overrides:
                stmt.value = ast.Constant(value=overrides[target_name])
                replaced.add(target_name)

    missing = [name for name in overrides if name not in replaced]
    if missing:
        sys.stderr.write(
            f"ERROR: {script_path} is missing top-level assignment(s): {', '.join(missing)}\n"
        )
        sys.exit(2)

    ast.fix_missing_locations(tree)
    code_obj = compile(tree, str(script_path), "exec")
    exec(code_obj, {"__name__": "__main__", "__file__": str(script_path)})


if __name__ == "__main__":
    main()
