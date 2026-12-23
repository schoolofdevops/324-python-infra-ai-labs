"""Build, tag, run and health-check a local container image."""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

import docker
import httpx
from docker.errors import BuildError, DockerException

VERSION = "1.0.0"
REPO = "opsgate-m15-web"
LAB_LABEL = {"opsgate.lab": "m15"}
LAB_FILTER = "opsgate.lab=m15"
HOST_IP = "127.0.0.1"
HOST_PORT = 8715
CONTAINER_NAME = "opsgate-m15-check"
CONTEXT = Path("labs/m15/work/service")
KEEP_LAST = 2
REGISTRY = "127.0.0.1:5001"
MANIFEST_TYPES = ", ".join([
    "application/vnd.docker.distribution.manifest.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
])


def cmd_ls(client, args):
    images = client.images.list(name=REPO, filters={"label": LAB_FILTER})
    tags = sorted((tag, image.short_id) for image in images for tag in image.tags if tag.startswith(REPO + ":"))
    containers = client.containers.list(all=True, filters={"label": LAB_FILTER})
    print(f"images ({REPO}): {len(tags)}")
    for tag, short_id in tags:
        print(f"  {tag}  {short_id}")
    print(f"containers (label {LAB_FILTER}): {len(containers)}")
    for container in sorted(containers, key=lambda c: c.name):
        print(f"  {container.name}  {container.status}")
    return 0


class ConfigError(Exception):
    """The tool cannot run because of how it was set up, not because a check failed."""


def short_sha(context):
    result = subprocess.run(
        ["git", "-C", str(context), "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True, timeout=10, check=False,
    )
    if result.returncode != 0:
        reason = (result.stderr.strip().splitlines() or ["git failed"])[0]
        raise ConfigError(f"no Git commit found in {context} ({reason}). Commit first, or pass --sha.")
    return result.stdout.strip()


def cmd_build(client, args):
    sha = args.sha or short_sha(args.context)
    tag = f"{REPO}:{VERSION}-{sha}"
    image, logs = client.images.build(
        path=str(args.context), dockerfile=args.dockerfile, tag=tag, rm=True, forcerm=True,
        buildargs={"APP_VERSION": VERSION}, labels={**LAB_LABEL, "opsgate.sha": sha},
    )
    for entry in logs:
        line = entry.get("stream", "").strip()
        if line.startswith("Step "):
            print(line)
    print(f"built {tag}  {image.short_id}")
    return 0


def probe(url, deadline):
    stop = time.monotonic() + deadline
    last = "no answer"
    attempts = 0
    while time.monotonic() < stop:
        attempts += 1
        try:
            response = httpx.get(url, timeout=httpx.Timeout(2.0))
            if response.status_code == 200 and response.json().get("status") == "ok":
                return True, attempts, response.json()
            last = f"HTTP {response.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            last = type(exc).__name__
        time.sleep(0.5)
    return False, attempts, last


def cmd_run_check(client, args):
    sha = args.sha or short_sha(args.context)
    tag = f"{REPO}:{VERSION}-{sha}"
    container = client.containers.create(
        tag, name=CONTAINER_NAME, labels=LAB_LABEL,
        ports={"8000/tcp": (HOST_IP, HOST_PORT)},
        environment={"START_DELAY": str(args.start_delay)},
    )
    healthy = False
    try:
        container.start()
        container.reload()
        bound = container.ports["8000/tcp"][0]
        print(f"running {tag} as {container.name}, bound to {bound['HostIp']}:{bound['HostPort']}")
        url = f"http://{HOST_IP}:{HOST_PORT}/healthz"
        print(f"probing {url} for up to {args.deadline:g}s")
        healthy, attempts, detail = probe(url, args.deadline)
        if healthy:
            print(f"HEALTHY after {attempts} probes: {detail}")
        else:
            print(f"NOT HEALTHY after {attempts} probes, last answer: {detail}")
        print("--- container logs ---")
        print(container.logs().decode().rstrip())
        print("--- end of logs ---")
    finally:
        container.remove(force=True)
        print(f"removed container {CONTAINER_NAME}")
    return 0 if healthy else 1


def created_key(image):
    """Docker writes the creation time with a fraction of any length. Pad it so strings sort in time order."""
    whole, _, fraction = image.attrs["Created"].rstrip("Z").partition(".")
    return f"{whole}.{fraction.ljust(9, '0')}"


def plan_prune(client, keep):
    images = client.images.list(name=REPO, filters={"label": LAB_FILTER})
    in_use = {c.attrs["Image"]: c.name for c in client.containers.list(all=True)}
    entries = sorted(
        ((created_key(image), tag, image) for image in images for tag in image.tags if tag.startswith(REPO + ":")),
        reverse=True,
    )
    plan = []
    for position, (_, tag, image) in enumerate(entries):
        if position < keep:
            plan.append({"action": "KEEP", "target": tag, "reason": f"one of the newest {keep}"})
        elif image.id in in_use:
            plan.append({"action": "SKIP", "target": tag, "reason": f"in use by container {in_use[image.id]}"})
        else:
            plan.append({"action": "DELETE", "target": tag, "reason": f"older than the newest {keep}"})
    return sorted(plan, key=lambda entry: entry["target"])


def cmd_prune(client, args):
    plan = plan_prune(client, args.keep)
    for entry in plan:
        print(f"{entry['action']:<7}{entry['target']}  {entry['reason']}")
    doomed = [entry for entry in plan if entry["action"] == "DELETE"]
    print(f"{len(doomed)} to delete")
    if not args.apply:
        print("dry run: nothing was changed. Add --apply to delete.")
        return 0
    for entry in doomed:
        client.images.remove(entry["target"])
        print(f"deleted {entry['target']}")
    return 0


def error_lines(build_log):
    text = "".join(entry.get("stream", "") for entry in build_log)
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    return [line.strip() for line in text.splitlines() if "Error" in line][-1:]


def cmd_push(client, args):
    sha = args.sha or short_sha(args.context)
    tag = f"{VERSION}-{sha}"
    image = client.images.get(f"{REPO}:{tag}")
    remote = f"{args.registry}/{REPO}"
    image.tag(remote, tag=tag)
    pushed = None
    for event in client.images.push(remote, tag=tag, stream=True, decode=True):
        if "error" in event:
            raise DockerException(event["error"])
        status = event.get("status", "")
        if " digest: " in status:
            pushed = status.split(" digest: ")[1].split()[0]
    image.reload()
    local = [d.split("@")[1] for d in image.attrs.get("RepoDigests", []) if d.startswith(remote + "@")]
    response = httpx.head(
        f"http://{args.registry}/v2/{REPO}/manifests/{tag}",
        headers={"Accept": MANIFEST_TYPES}, timeout=httpx.Timeout(2.0),
    )
    registry = response.headers.get("docker-content-digest")
    print(f"pushed   : {pushed}")
    print(f"registry : {registry}")
    print(f"local    : {local[0] if local else None}")
    if pushed and pushed == registry and local and local[0] == pushed:
        print("digests match")
        return 0
    print("DIGESTS DIFFER")
    return 1


def build_parser():
    parser = argparse.ArgumentParser(prog="image_tool.py", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ls", help="list the lab's images and containers")
    build = sub.add_parser("build", help="build and tag the image for the current commit")
    run = sub.add_parser("run-check", help="run the image, probe its health, remove the container")
    push = sub.add_parser("push", help="push the image to a local registry and compare digests")
    for command in (build, run, push):
        command.add_argument("--context", type=Path, default=CONTEXT, help="folder with the Dockerfile")
        command.add_argument("--sha", help="short SHA to use instead of reading it from Git")
    run.add_argument("--deadline", type=float, default=15.0, help="seconds to wait for a healthy answer")
    run.add_argument("--start-delay", type=float, default=3.0, help="seconds the service takes to become ready")
    prune = sub.add_parser("prune", help="delete old lab images; a dry run unless --apply is given")
    prune.add_argument("--keep", type=int, default=KEEP_LAST, help="how many of the newest images to keep")
    prune.add_argument("--apply", action="store_true", help="delete for real; without it the plan is only printed")
    build.add_argument("--dockerfile", default="Dockerfile", help="Dockerfile name inside the context")
    push.add_argument("--registry", default=REGISTRY, help="registry address, host and port")
    return parser


COMMANDS = {"ls": cmd_ls, "build": cmd_build, "run-check": cmd_run_check, "prune": cmd_prune, "push": cmd_push}


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        client = docker.from_env()
        return COMMANDS[args.command](client, args)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except BuildError as exc:
        print(f"build failed: {exc.msg}", file=sys.stderr)
        for line in error_lines(exc.build_log):
            print(f"  {line}", file=sys.stderr)
        return 1
    except DockerException as exc:
        print(f"docker error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
