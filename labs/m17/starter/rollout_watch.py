#!/usr/bin/env python3
"""Watch a Deployment rollout on the lab cluster, and restart it safely."""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

import urllib3
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException

LAB_CONTEXT = "kind-opsgate-m17"
LAB_NAMESPACE = "rollout-lab"
API_TIMEOUT = 5  # seconds allowed for one API call


class ToolError(Exception):
    """A configuration, usage or connection problem. Exit code 2."""


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Watch a Deployment rollout.")
    parser.add_argument("--kubeconfig", default=os.environ.get("KUBECONFIG"))
    parser.add_argument("--context", default=LAB_CONTEXT)
    parser.add_argument("--namespace", default=LAB_NAMESPACE)
    parser.add_argument("--name", default="web")
    parser.add_argument("--deadline", type=float, default=60.0)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--stream", action="store_true", help="watch with a stream instead of polling (Optional B)")
    parser.add_argument("--list", action="store_true", help="list Deployments and Pods, then exit")
    parser.add_argument("--restart", action="store_true", help="plan a rolling restart")
    parser.add_argument("--apply", action="store_true", help="carry out the restart")
    parser.add_argument("--save-capture", help="write the final Deployment and Pods to this file")
    parser.add_argument("--from-capture", help="read a saved capture instead of the cluster")
    args = parser.parse_args(argv)
    if args.apply and not args.restart:
        parser.error("--apply only works together with --restart")
    return args


# ---- supplied: capture files, report ------------------------------------


def save_capture(path, dep, pods):
    api = client.ApiClient()
    data = {
        "deployment": api.sanitize_for_serialization(dep),
        "pods": [api.sanitize_for_serialization(p) for p in pods],
    }
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)


def load_capture(path):
    try:
        with open(path) as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        raise ToolError(f"cannot read capture {path}: {exc}")
    api = client.ApiClient()
    dep = api.deserialize(json.dumps(data["deployment"]), "V1Deployment", "application/json")
    pods = [api.deserialize(json.dumps(p), "V1Pod", "application/json") for p in data["pods"]]
    return dep, pods


def print_report(dep, state, waited, deadline, lines):
    status = dep.status
    print(f"deployment : {dep.metadata.namespace}/{dep.metadata.name}")
    print(f"state      : {state}")
    print(f"generation : {dep.metadata.generation} (observed {status.observed_generation})")
    print(
        f"replicas   : desired {dep.spec.replicas}, updated {status.updated_replicas or 0}, "
        f"available {status.available_replicas or 0}, total {status.replicas or 0}"
    )
    if waited is None:
        print("waited     : recorded capture, no waiting")
    else:
        print(f"waited     : {waited:.1f}s of {deadline:g}s")
    if lines:
        print("evidence   :")
        for line in lines:
            print(f"  {line}")


# ---- Part B: connect and list (you write these) ---------------------------------------------


def connect(args):
    raise ToolError("connect() is not written yet (Part B)")


def list_workloads(apps, core, args):
    raise ToolError("list_workloads() is not written yet (Part B)")


# ---- Part C: decide the rollout state ---------------------------------------


def decide(dep, timed_out):
    return "UNKNOWN"  # Part C replaces this


def watch(apps, args):
    raise ToolError("watch() is not written yet (Part C)")


# ---- Part D: explain a stall ---------------------------------------------------


def list_pods(core, dep):
    return []  # Part D replaces this


def short(text):
    """Keep the first sentence and the first two colon-separated parts of a long message."""
    first = (text or "").split(". ")[0]
    return ": ".join(first.split(": ")[:2])


def evidence(pods):
    return []  # Part D replaces this


def run_watch(apps, core, args):
    if args.stream:
        raise ToolError("--stream is not written yet (Optional B)")
    dep, state, waited = watch(apps, args)
    pods = list_pods(core, dep)
    lines = [] if state == "COMPLETE" else evidence(pods)
    print_report(dep, state, waited, args.deadline, lines)
    if args.save_capture:
        save_capture(args.save_capture, dep, pods)
    return 0 if state == "COMPLETE" else 1


def run_capture(args):
    dep, pods = load_capture(args.from_capture)
    state = decide(dep, timed_out=True)  # a recording cannot change, so waiting is pointless
    lines = [] if state == "COMPLETE" else evidence(pods)
    print_report(dep, state, None, args.deadline, lines)
    return 0 if state == "COMPLETE" else 1


# ---- Part E: restart safely -------------------------------------------------------


def refuse(target, reason):
    print("plan:")
    print(f"  REFUSE {target}  {reason}")
    return 1


def restart(apps, core, args):
    raise ToolError("restart() is not written yet (Part E)")


def main(argv=None):
    sys.stdout.reconfigure(line_buffering=True)  # keep stdout and stderr in order on a terminal
    args = parse_args(argv)
    try:
        if args.from_capture:
            if args.restart or args.list:
                raise ToolError("--from-capture only reads; it cannot be combined with --list or --restart")
            return run_capture(args)
        apps, core = connect(args)
        if args.list:
            return list_workloads(apps, core, args)
        if args.restart:
            return restart(apps, core, args)
        return run_watch(apps, core, args)
    except ToolError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
