"""Show what PyYAML makes of a few unquoted values, then of the same values in quotes."""
from pathlib import Path

import yaml

HERE = Path(__file__).parent


def show(label, path):
    with path.open(encoding="utf-8") as handle:
        rack = yaml.safe_load(handle)["racks"]["R01"]
    print(label)
    for key in ("country", "notify", "policy_version"):
        value = rack[key]
        print(f"  {key:<15}: {value!r} ({type(value).__name__})")


show("as shipped:", HERE / "broken-policy.yaml")
show("quoted    :", HERE / "fixed-policy.yaml")
