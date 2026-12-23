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


def load_policy():
    with open(POLICY_PATH, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def containers_of(doc):
    """Yield (label, container) for every init container and container."""
    pod = doc.get("spec", {}).get("template", {}).get("spec", {})
    for group in ("initContainers", "containers"):
        for container in pod.get(group) or []:
            yield f"{group}/{container.get('name', '?')}", container


def check_namespace(doc, policy):
    namespace = doc.get("metadata", {}).get("namespace", "default")
    if namespace in policy["allowed_namespaces"]:
        return []
    return [("-", "metadata.namespace", f"namespace '{namespace}' is not allowed")]


def check_image(container):
    image = container.get("image", "")
    if "@sha256:" in image:
        return []
    name = image.rsplit("/", 1)[-1]
    if ":" not in name:
        return [("image", "no tag, so the cluster pulls latest")]
    if name.endswith(":latest"):
        return [("image", "tag ':latest' is not pinned")]
    return []


def check_resources(container, policy):
    problems = []
    limits = (container.get("resources") or {}).get("limits") or {}
    for name in policy["require_limits"]:
        if name not in limits:
            problems.append((f"resources.limits.{name}", f"missing {name} limit"))
    if container.get("name") in policy["gpu_containers"] and "nvidia.com/gpu" not in limits:
        problems.append(("resources.limits.nvidia.com/gpu", "missing GPU limit"))
    return problems


def check_security(container, policy):
    if not policy["require_non_root"]:
        return []
    if (container.get("securityContext") or {}).get("runAsNonRoot") is True:
        return []
    return [("securityContext.runAsNonRoot", "container may run as root")]


def check_doc(doc, policy):
    """Return (container, field, reason) for every problem in one document."""
    problems = check_namespace(doc, policy)
    if doc.get("kind") in WORKLOADS:
        for label, container in containers_of(doc):
            found = check_image(container) + check_resources(container, policy) + check_security(container, policy)
            for field, reason in found:
                problems.append((label, field, reason))
    return problems


def main():
    if len(sys.argv) != 2:
        print("Usage: python3 check_manifests.py <manifest.yaml|folder>", file=sys.stderr)
        return 2
    target = Path(sys.argv[1])
    if target.is_dir():
        paths = sorted(target.glob("*.yaml"))
    elif target.is_file():
        paths = [target]
    else:
        print(f"FATAL: {target} not found", file=sys.stderr)
        return 2
    policy = load_policy()
    violations = []
    for path in paths:
        try:
            docs = load_docs(path)
        except yaml.YAMLError as exc:
            print(f"FATAL: cannot parse {path}: {exc}", file=sys.stderr)
            return 2
        for index, doc in enumerate(docs):
            if doc is None:
                continue
            kind_name = f"{doc['kind']}/{doc['metadata']['name']}"
            for container, field, reason in check_doc(doc, policy):
                violations.append((str(path), index, kind_name, container, field, reason))
    if violations:
        for row in sorted(violations):
            print(" | ".join(str(part) for part in row))
        return 1
    print(f"PASS: {len(paths)} file(s) checked, no violations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
