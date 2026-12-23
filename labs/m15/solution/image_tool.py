"""Build, tag, run and health-check a local container image."""
import argparse
import subprocess
import sys
import time
from pathlib import Path

import docker
import httpx
from docker.errors import DockerException

VERSION = "1.0.0"
REPO = "opsgate-m15-web"
LAB_LABEL = {"opsgate.lab": "m15"}
LAB_FILTER = "opsgate.lab=m15"
HOST_IP = "127.0.0.1"
HOST_PORT = 8715
CONTAINER_NAME = "opsgate-m15-check"
CONTEXT = Path("labs/m15/work/service")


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
        path=str(args.context), tag=tag, rm=True, forcerm=True,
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


def build_parser():
    parser = argparse.ArgumentParser(prog="image_tool.py", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ls", help="list the lab's images and containers")
    build = sub.add_parser("build", help="build and tag the image for the current commit")
    run = sub.add_parser("run-check", help="run the image, probe its health, remove the container")
    for command in (build, run):
        command.add_argument("--context", type=Path, default=CONTEXT, help="folder with the Dockerfile")
        command.add_argument("--sha", help="short SHA to use instead of reading it from Git")
    run.add_argument("--deadline", type=float, default=15.0, help="seconds to wait for a healthy answer")
    run.add_argument("--start-delay", type=float, default=3.0, help="seconds the service takes to become ready")
    return parser


COMMANDS = {"ls": cmd_ls, "build": cmd_build, "run-check": cmd_run_check}


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        client = docker.from_env()
        return COMMANDS[args.command](client, args)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except DockerException as exc:
        print(f"docker error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
