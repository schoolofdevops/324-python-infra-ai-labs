"""Render the Deployment template with one values file."""

import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined, UndefinedError

TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "templates"


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 render.py <values.yaml> <output.yaml>", file=sys.stderr)
        return 2
    values_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    values = yaml.safe_load(values_path.read_text(encoding="utf-8"))
    env = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
    )
    try:
        text = env.get_template("deployment.yaml.j2").render(**values)
    except UndefinedError as exc:
        print(f"FATAL: {values_path}: {exc.message}", file=sys.stderr)
        return 2
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    print(f"rendered {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
