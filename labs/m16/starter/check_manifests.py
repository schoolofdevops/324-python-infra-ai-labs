"""Check Kubernetes manifests against the team policy."""

import sys
from pathlib import Path

import yaml

POLICY_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "team-policy.yaml"
WORKLOADS = ("Deployment", "StatefulSet")


def load_docs(path):
    """Return every YAML document in one file, empty ones included."""
    with open(path, encoding="utf-8") as handle:
        return list(yaml.safe_load_all(handle))


def main():
    target = Path(sys.argv[1])
    for path in sorted(target.glob("*.yaml")):
        for index, doc in enumerate(load_docs(path)):
            if doc is None:
                print(f"{path} doc {index}: empty")
                continue
            print(f"{path} doc {index}: {doc['kind']}/{doc['metadata']['name']}")


if __name__ == "__main__":
    main()
