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


# ---- Part B: connect and list ---------------------------------------------

def connect(args):
    if args.context != LAB_CONTEXT:
        raise ToolError(f"refused: context {args.context!r} is not the lab cluster {LAB_CONTEXT!r}")
    if not args.kubeconfig:
        raise ToolError("no kubeconfig: pass --kubeconfig or set KUBECONFIG")
    try:
        config.load_kube_config(config_file=args.kubeconfig, context=args.context)
    except config.ConfigException as exc:
        raise ToolError(f"cannot load kubeconfig: {exc}")
    host = client.Configuration.get_default_copy().host
    if not host.startswith(("https://127.0.0.1", "https://localhost")):
        raise ToolError(f"refused: API server {host} is not on this machine")
    api = client.ApiClient()
    return client.AppsV1Api(api), client.CoreV1Api(api)


def list_workloads(apps, core, args):
    deployments = apps.list_namespaced_deployment(args.namespace, _request_timeout=API_TIMEOUT)
    for dep in deployments.items:
        print(f"deployment {dep.metadata.name}: replicas={dep.spec.replicas} image={dep.spec.template.spec.containers[0].image}")
    pods = core.list_namespaced_pod(args.namespace, _request_timeout=API_TIMEOUT)
    for pod in pods.items:
        print(f"pod {pod.metadata.name}: phase={pod.status.phase}")
    return 0


# ---- Part C: decide the rollout state ---------------------------------------

def decide(dep, timed_out):
    status = dep.status
    if dep.spec is None or status is None or dep.spec.replicas is None or dep.metadata.generation is None:
        return "UNKNOWN"
    wanted = dep.spec.replicas
    counts = [status.updated_replicas or 0, status.available_replicas or 0, status.replicas or 0]
    if (status.observed_generation or 0) >= dep.metadata.generation and all(c == wanted for c in counts):
        return "COMPLETE"
    for cond in status.conditions or []:
        if cond.type == "Progressing" and cond.reason == "ProgressDeadlineExceeded":
            return "STALLED"
    return "STALLED" if timed_out else "PROGRESSING"


def watch(apps, args):
    start = time.monotonic()
    last = None
    reads = 0
    while True:
        dep = apps.read_namespaced_deployment(args.name, args.namespace, _request_timeout=API_TIMEOUT)
        reads += 1
        waited = time.monotonic() - start
        state = decide(dep, timed_out=waited >= args.deadline)
        seen = (state, dep.status.updated_replicas, dep.status.available_replicas)
        if seen != last:
            print(f"[{waited:5.1f}s] {state} updated={seen[1] or 0} available={seen[2] or 0}", file=sys.stderr)
            last = seen
        if state != "PROGRESSING":
            print(f"api calls: {reads}", file=sys.stderr)
            return dep, state, waited
        time.sleep(args.interval)


# ---- Part D: explain a stall ---------------------------------------------------

def watch_stream(apps, args):
    from kubernetes.watch import Watch

    start = time.monotonic()
    events = 0
    stream = Watch()
    for event in stream.stream(
        apps.list_namespaced_deployment,
        args.namespace,
        field_selector=f"metadata.name={args.name}",
        timeout_seconds=int(args.deadline),
        _request_timeout=args.deadline + API_TIMEOUT,
    ):
        events += 1
        dep = event["object"]
        waited = time.monotonic() - start
        state = decide(dep, timed_out=False)
        print(f"[{waited:5.1f}s] {event['type']} {state}", file=sys.stderr)
        if state != "PROGRESSING":
            stream.stop()
            print(f"api calls: 1 stream, {events} events", file=sys.stderr)
            return dep, state, waited
    # the stream ended without a verdict, so the deadline has passed
    dep = apps.read_namespaced_deployment(args.name, args.namespace, _request_timeout=API_TIMEOUT)
    waited = time.monotonic() - start
    print(f"api calls: 1 stream, {events} events, 1 read", file=sys.stderr)
    return dep, decide(dep, timed_out=True), waited


def list_pods(core, dep):
    selector = ",".join(f"{k}={v}" for k, v in sorted(dep.spec.selector.match_labels.items()))
    pods = core.list_namespaced_pod(dep.metadata.namespace, label_selector=selector, _request_timeout=API_TIMEOUT)
    return pods.items


def short(text):
    """Keep the first sentence and the first two colon-separated parts of a long message."""
    first = (text or "").split(". ")[0]
    return ": ".join(first.split(": ")[:2])


def evidence(pods):
    lines = []
    for pod in sorted(pods, key=lambda p: p.metadata.name):
        for cs in pod.status.container_statuses or []:
            waiting = cs.state.waiting if cs.state else None
            if waiting:
                lines.append(f"{pod.metadata.name} {cs.name} waiting {waiting.reason}: {short(waiting.message)}")
        for cond in pod.status.conditions or []:
            if cond.type == "PodScheduled" and cond.status == "False":
                lines.append(f"{pod.metadata.name} PodScheduled False {cond.reason}: {short(cond.message)}")
    return lines


def run_watch(apps, core, args):
    dep, state, waited = (watch_stream if args.stream else watch)(apps, args)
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
    target = f"{args.namespace}/{args.name}"
    if args.namespace != LAB_NAMESPACE:
        return refuse(target, f"namespace is outside {LAB_NAMESPACE}")
    dep = apps.read_namespaced_deployment(args.name, args.namespace, _request_timeout=API_TIMEOUT)
    state = decide(dep, timed_out=False)
    if state != "COMPLETE":
        return refuse(target, f"rollout is {state}, not COMPLETE")
    stamp = datetime.now(timezone.utc).isoformat()
    body = {"spec": {"template": {"metadata": {"annotations": {"kubectl.kubernetes.io/restartedAt": stamp}}}}}
    apps.patch_namespaced_deployment(args.name, args.namespace, body, dry_run="All", _request_timeout=API_TIMEOUT)
    print("plan:")
    print(f"  RESTART {target}  rolling restart of a COMPLETE rollout")
    print("server dry-run: accepted")
    if not args.apply:
        print("dry run: nothing changed. Add --apply to restart.")
        return 0
    apps.patch_namespaced_deployment(args.name, args.namespace, body, _request_timeout=API_TIMEOUT)
    print("applied: restart started")
    return run_watch(apps, core, args)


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
    except ApiException as exc:
        print(f"error: API server answered {exc.status} {exc.reason}", file=sys.stderr)
        return 2
    except urllib3.exceptions.HTTPError as exc:
        print(f"error: cannot reach the API server ({type(exc).__name__})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
