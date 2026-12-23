#!/usr/bin/env python3
"""release_tool.py - next version, changelog and a fail-closed release gate.

Exit codes: 0 plan printed, tag created or nothing to do
            1 release refused (failing, pending or missing check, or a tag conflict)
            2 usage, git or connection problem
"""
import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import httpx

DEFAULT_REPO = "labs/m18/work/sample-repo"
DEFAULT_API = "http://127.0.0.1:8718"
API_REPO = "cloudpulse/sample-service"
REQUIRED_CHECKS = ["tests", "lint"]
MAX_PAGES = 50
TIMEOUT = httpx.Timeout(2.0)
LEVEL_NAMES = {0: "none", 1: "patch", 2: "minor", 3: "major"}

CONVENTIONAL = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?: (?P<desc>.+)$"
)


class ToolError(Exception):
    """A git, configuration or connection problem. The tool exits 2."""


# ---------------------------------------------------------------- git helpers

def git(repo, *args):
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True, text=True, timeout=10, check=False,
        )
    except FileNotFoundError:
        raise ToolError("git was not found on PATH")
    except subprocess.TimeoutExpired:
        raise ToolError("git took longer than 10 seconds")


def resolve(repo, ref):
    done = git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    if done.returncode != 0:
        raise ToolError(f"{ref!r} is not a commit in {repo}")
    return done.stdout.strip()


def latest_tag(repo, sha):
    done = git(repo, "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*", sha)
    return done.stdout.strip() if done.returncode == 0 else None


def commits_since(repo, tag, sha):
    span = f"{tag}..{sha}" if tag else sha
    done = git(repo, "log", "--format=%H%x1f%s", span)
    if done.returncode != 0:
        raise ToolError(f"git log failed: {done.stderr.strip()}")
    pairs = [line.split("\x1f", 1) for line in done.stdout.splitlines() if line]
    return [(sha_, subject) for sha_, subject in pairs]


def commit_day(repo, sha):
    return git(repo, "log", "-1", "--format=%cs", sha).stdout.strip()


def bump_version(tag, level):
    major, minor, patch = (int(part) for part in (tag or "v0.0.0").lstrip("v").split("."))
    if level == 3:
        return f"{major + 1}.0.0"
    if level == 2:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


# ------------------------------------------------------------ Part A: version

def parse_subject(subject):
    match = CONVENTIONAL.match(subject)
    return match.groupdict() if match else None


def level(subject):
    parsed = parse_subject(subject)
    if parsed is None:
        return 0
    if parsed["bang"]:
        return 3
    if parsed["type"] == "feat":
        return 2
    if parsed["type"] == "fix":
        return 1
    return 0


def next_version(tag, subjects):
    top = max((level(subject) for subject in subjects), default=0)
    return top, (bump_version(tag, top) if top else None)


# ---------------------------------------------------------- Part B: changelog

SECTIONS = [("breaking", "Breaking changes"), ("feat", "Features"), ("fix", "Fixes")]


def render_changelog(version, day, commits):
    groups = {key: [] for key, _ in SECTIONS}
    for sha, subject in commits:
        parsed = parse_subject(subject)
        if parsed is None:
            continue
        key = "breaking" if parsed["bang"] else parsed["type"]
        if key in groups:
            groups[key].append(f"- {parsed['desc']} (`{sha[:7]}`)")
    lines = [f"## {version} - {day}", ""]
    for key, title in SECTIONS:
        if groups[key]:
            lines += [f"### {title}", *groups[key], ""]
    return "\n".join(lines)


# --------------------------------------------------------------- Part C: gate

PAGE_SIZE = 1  # lab only: tiny pages, so the answer needs a second request


def get_with_retry(client, url, params):
    """GET, and wait when the server says 429 with a Retry-After in seconds."""
    for _ in range(3):
        response = client.get(url, params=params)
        if response.status_code != 429:
            return response
        try:
            wait = min(int(response.headers.get("Retry-After", "1")), 5)
        except ValueError:
            wait = 1
        print(f"rate limited, waiting {wait}s", file=sys.stderr)
        time.sleep(wait)
    return response


def fetch_check_runs(api, token, sha):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    url = f"{api}/repos/{API_REPO}/commits/{sha}/check-runs"
    params = {"per_page": PAGE_SIZE}
    runs = []
    try:
        with httpx.Client(timeout=TIMEOUT, headers=headers) as client:
            for _ in range(MAX_PAGES):
                response = get_with_retry(client, url, params)
                response.raise_for_status()
                body = response.json()
                if not isinstance(body, dict) or not isinstance(body.get("check_runs"), list):
                    raise ToolError("the CI API answer has no check_runs list")
                runs.extend(body["check_runs"])
                url = response.links.get("next", {}).get("url")
                params = None  # the next link already carries per_page and page
                if not url:
                    return runs
    except httpx.TimeoutException:
        raise ToolError(f"the CI API at {api} did not answer within 2 seconds")
    except httpx.ConnectError:
        raise ToolError(f"cannot connect to the CI API at {api}")
    except httpx.HTTPStatusError as exc:
        raise ToolError(f"the CI API answered HTTP {exc.response.status_code}")
    except ValueError:
        raise ToolError("the CI API answered with something that is not JSON")
    raise ToolError(f"more than {MAX_PAGES} pages of check runs")


def check_state(runs, sha, name):
    """One word per required check: success, failure, pending or missing."""
    mine = [run for run in runs if run.get("name") == name and run.get("head_sha") == sha]
    if not mine:
        return "missing"
    if any(run.get("status") != "completed" for run in mine):
        return "pending"
    if all(run.get("conclusion") == "success" for run in mine):
        return "success"
    return "failure"


def gate(runs, sha):
    """Return (states, problems). Only a completed success on this exact SHA passes."""
    states = {name: check_state(runs, sha, name) for name in REQUIRED_CHECKS}
    problems = [f"{name} is {state}" for name, state in states.items() if state != "success"]
    return states, problems


# ------------------------------------------------------------ Part D: release

def plan_release(repo, ref, api, token):
    sha = resolve(repo, ref)
    tag = latest_tag(repo, sha)
    plan = {"ref": ref, "commit": sha[:12], "last tag": tag or "(none)"}
    if tag and resolve(repo, tag) == sha:
        plan.update(action="NOOP", target=tag, reason=f"{tag} already points at this commit")
        return plan, sha
    commits = commits_since(repo, tag, sha)
    top, version = next_version(tag, [subject for _, subject in commits])
    if not top:
        plan.update(action="REFUSE", reason="no feat, fix or breaking commit since the last tag")
        return plan, sha
    target = f"v{version}"
    plan["next tag"] = f"{target} ({LEVEL_NAMES[top]})"
    existing = git(repo, "rev-parse", "--verify", "--quiet", f"refs/tags/{target}^{{commit}}")
    if existing.returncode == 0 and existing.stdout.strip() != sha:
        plan.update(action="REFUSE", target=target,
                    reason=f"{target} already points at {existing.stdout.strip()[:12]}")
        return plan, sha
    if not token:
        raise ToolError("LAB_TOKEN is not set")
    runs = fetch_check_runs(api, token, sha)
    states, problems = gate(runs, sha)
    plan["checks"] = " ".join(f"{name}={state}" for name, state in states.items())
    plan["checks"] += f" ({len(runs)} runs returned)"
    if problems:
        plan.update(action="REFUSE", target=target, reason="; ".join(problems))
    else:
        plan.update(action="TAG", target=target)
    return plan, sha


def print_plan(plan, mode):
    print("release plan")
    for key in ("ref", "commit", "last tag", "next tag", "checks", "action", "target", "reason"):
        if key in plan:
            print(f"  {key:<9}: {plan[key]}")
    print(f"  {'mode':<9}: {mode}")


def cmd_release(args):
    plan, sha = plan_release(args.repo, args.ref, args.api, os.environ.get("LAB_TOKEN"))
    action = plan["action"]
    if action == "TAG" and args.apply:
        done = git(args.repo, "tag", plan["target"], sha)
        if done.returncode != 0:
            raise ToolError(f"git tag failed: {done.stderr.strip()}")
        print_plan(plan, "applied, tag created")
    elif action == "TAG":
        print_plan(plan, "dry-run, nothing changed (add --apply to create the tag)")
    elif action == "NOOP":
        print_plan(plan, "nothing to do")
    else:
        print_plan(plan, "refused" + (", --apply cannot override" if args.apply else ""))
    return 1 if action == "REFUSE" else 0


def cmd_next_version(args):
    sha = resolve(args.repo, args.ref)
    tag = latest_tag(args.repo, sha)
    commits = commits_since(args.repo, tag, sha)
    top, version = next_version(tag, [subject for _, subject in commits])
    print(f"last tag     : {tag or '(none)'}")
    print(f"commits      : {len(commits)} since {tag or 'the start'}")
    print(f"bump         : {LEVEL_NAMES[top]}")
    print(f"next version : {version or '(nothing to release)'}")
    return 0


def cmd_changelog(args):
    sha = resolve(args.repo, args.ref)
    tag = latest_tag(args.repo, sha)
    commits = commits_since(args.repo, tag, sha)
    top, version = next_version(tag, [subject for _, subject in commits])
    if not top:
        raise ToolError("no feat, fix or breaking commit since the last tag")
    text = render_changelog(version, commit_day(args.repo, sha), commits)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n")
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=DEFAULT_REPO, help="path to the Git repository")
    parser.add_argument("--api", default=os.environ.get("CI_API_URL", DEFAULT_API))
    sub = parser.add_subparsers(dest="command", required=True)
    for name, func, text in (
        ("next-version", cmd_next_version, "print the next semantic version"),
        ("changelog", cmd_changelog, "print or write the changelog section"),
        ("release", cmd_release, "plan, and with --apply create, the release tag"),
    ):
        p = sub.add_parser(name, help=text)
        p.add_argument("--ref", default="HEAD", help="commit to release (default HEAD)")
        p.set_defaults(func=func)
        if name == "changelog":
            p.add_argument("--output", help="write the section to this file")
        if name == "release":
            p.add_argument("--apply", action="store_true", help="create the tag")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ToolError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
