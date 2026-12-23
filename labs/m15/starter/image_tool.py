"""Build, tag, run and health-check a local container image."""
import argparse
import sys
from pathlib import Path

VERSION = "1.0.0"
REPO = "opsgate-m15-web"
LAB_LABEL = {"opsgate.lab": "m15"}
LAB_FILTER = "opsgate.lab=m15"
HOST_IP = "127.0.0.1"
HOST_PORT = 8715
CONTAINER_NAME = "opsgate-m15-check"
CONTEXT = Path("labs/m15/work/service")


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


def main(argv=None):
    args = build_parser().parse_args(argv)
    print(f"command: {args.command}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
