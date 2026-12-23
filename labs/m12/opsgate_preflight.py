"""opsgate preflight: host checks with a fixed exit-code contract.

Exit codes: 0 = all checks pass, 1 = a check found a problem, 2 = the run could not finish.
"""
import argparse
import configparser
import fcntl
import json
import os
import subprocess
import sys
from pathlib import Path

EXIT_OK, EXIT_FAILED, EXIT_ERROR = 0, 1, 2
DEFAULT_MIN_MEMORY_MIB = 16384


class ToolError(Exception):
    """A command could not give an answer: missing, hung or unreadable."""


def run_tool(argv, timeout=1.0):
    """Run one command as an argument list. Never uses a shell."""
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    except FileNotFoundError as exc:
        raise ToolError(f"{argv[0]}: command not found") from exc
    except subprocess.TimeoutExpired as exc:
        raise ToolError(f"{' '.join(argv)}: no answer after {timeout} s") from exc


def finding(resource, status, reason, source):
    return {"resource": resource, "status": status, "reason": reason, "source": source, "observed_at": None}


def read_capture(directory, name):
    path = Path(directory) / name
    try:
        return path.read_text(), str(path)
    except OSError as exc:
        raise ToolError(f"cannot read {path}: {exc.strerror}") from exc


def read_live_disk():
    """Ask this machine for disk numbers. Two read-only commands, argument lists, 5 s timeout each."""
    uname = run_tool(["uname", "-a"], timeout=5.0)
    print(f"preflight: uname: {uname.stdout.strip()}", file=sys.stderr)
    df = run_tool(["df", "-Pk"], timeout=5.0)
    if df.returncode != 0:
        raise ToolError("df -Pk failed")
    return df.stdout, "live: df -Pk"


def check_disk(df_text, mount, source):
    for line in df_text.splitlines()[1:]:
        parts = line.split(None, 5)
        if len(parts) < 6 or parts[5] != mount:
            continue
        try:
            free_gib = int(parts[3]) / 1024 ** 2
        except ValueError:
            break
        if free_gib < 0:
            break
        if free_gib < 10.0:
            status = "CRITICAL"
        elif free_gib < 25.0:
            status = "WARN"
        else:
            status = "OK"
        return finding("disk", status, f"{free_gib:.1f} GiB free on {mount}", source)
    return finding("disk", "UNKNOWN", f"no usable df row for {mount}", source)


def check_memory(meminfo_text, minimum_mib, source):
    for line in meminfo_text.splitlines():
        if line.startswith("MemAvailable:"):
            try:
                available_mib = int(line.split()[1]) / 1024
            except (IndexError, ValueError):
                break
            status = "OK" if available_mib >= minimum_mib else "CRITICAL"
            reason = f"{available_mib:.0f} MiB available, minimum {minimum_mib} MiB"
            return finding("memory", status, reason, source)
    return finding("memory", "UNKNOWN", "no MemAvailable line", source)


def check_unit(systemctl_text, unit, source):
    state = systemctl_text.strip()
    if state == "active":
        return finding("systemd", "OK", f"{unit} is active", source)
    if state in ("inactive", "failed"):
        return finding("systemd", "CRITICAL", f"{unit} is {state}", source)
    return finding("systemd", "UNKNOWN", f"{unit} reported {state!r}", source)


def overall(findings):
    statuses = {item["status"] for item in findings}
    for status in ("CRITICAL", "UNKNOWN", "WARN", "OK"):
        if status in statuses:
            return status
    return "UNKNOWN"


def render_text(findings, result):
    lines = [f"{item['resource']:<8}{item['status']:<10}{item['reason']}" for item in findings]
    lines.append(f"result: {result}")
    return "\n".join(lines)


def run_check(args, minimum_mib):
    print(f"preflight: reading captures from {args.from_capture}", file=sys.stderr)
    if args.live_readonly:
        df_text, df_source = read_live_disk()
    else:
        df_text, df_source = read_capture(args.from_capture, "df.txt")
    mem_text, mem_source = read_capture(args.from_capture, "meminfo.txt")
    unit_text, unit_source = read_capture(args.from_capture, "systemctl.txt")
    findings = [
        check_disk(df_text, args.mount, df_source),
        check_memory(mem_text, minimum_mib, mem_source),
        check_unit(unit_text, args.unit, unit_source),
    ]
    findings.sort(key=lambda item: item["resource"])
    result = overall(findings)
    if args.format == "json":
        print(json.dumps({"result": result, "findings": findings}, indent=2, sort_keys=True))
    else:
        print(render_text(findings, result))
    return EXIT_OK if result == "OK" else EXIT_FAILED


def to_int(text, name):
    try:
        return int(text)
    except ValueError as exc:
        raise ToolError(f"{name} must be a whole number, got {text!r}") from exc


def resolve_min_memory(flag_value, config_path):
    """Pick the setting: command-line flag, then environment variable, then config file, then default."""
    if flag_value is not None:
        return flag_value, "command-line flag"
    env_value = os.environ.get("OPSGATE_MIN_MEMORY_MIB")
    if env_value is not None:
        return to_int(env_value, "OPSGATE_MIN_MEMORY_MIB"), "environment variable"
    if config_path:
        reader = configparser.ConfigParser()
        try:
            found = reader.read(config_path)
        except configparser.Error as exc:
            raise ToolError(f"config file {config_path} is not valid: {exc.message}") from exc
        if not found:
            raise ToolError(f"cannot read config file {config_path}")
        value = reader.get("preflight", "min_memory_mib", fallback=None)
        if value is not None:
            return to_int(value, "min_memory_mib"), "config file"
    return DEFAULT_MIN_MEMORY_MIB, "default"


def take_lock(path):
    """Hold an exclusive lock for the life of this process, or refuse to start.

    The operating system drops the lock when the process ends, even after a crash,
    so a stale lock file can never block the next run.
    """
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "w")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        handle.close()
        raise ToolError(f"another run holds {path}; this run did not start") from exc
    return handle


def build_parser():
    parser = argparse.ArgumentParser(prog="opsgate_preflight.py", description="Host preflight checks.")
    parser.add_argument("--lock-file", metavar="FILE", help="refuse to run while another run holds this lock")
    commands = parser.add_subparsers(dest="command", required=True)
    tool = commands.add_parser("run-tool", help="run one read-only command with a timeout")
    tool.add_argument("--timeout", type=float, default=1.0, help="seconds to wait (default 1.0)")
    tool.add_argument("argv", nargs="+", help="the command and its arguments")
    check = commands.add_parser("check", help="run the disk, memory and systemd checks")
    check.add_argument("--from-capture", required=True, metavar="DIR",
                       help="folder with df.txt, meminfo.txt and systemctl.txt")
    check.add_argument("--format", choices=["text", "json"], default="text")
    check.add_argument("--mount", default="/", help="mount point to check (default /)")
    check.add_argument("--unit", default="sshd.service", help="systemd unit named in the report")
    check.add_argument("--live-readonly", action="store_true",
                       help="read disk from the real df -Pk on this machine")
    check.add_argument("--config", metavar="FILE", help="settings file (see preflight.ini)")
    check.add_argument("--min-memory-mib", type=int, metavar="N",
                       help="least MemAvailable that passes (default 16384)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        lock = take_lock(args.lock_file) if args.lock_file else None  # kept open until exit
        if args.command == "run-tool":
            done = run_tool(args.argv, args.timeout)
            print(done.stdout, end="")
            return EXIT_OK if done.returncode == 0 else EXIT_FAILED
        if args.command == "check":
            minimum, origin = resolve_min_memory(args.min_memory_mib, args.config)
            print(f"preflight: min_memory_mib={minimum} (from {origin})", file=sys.stderr)
            return run_check(args, minimum)
    except ToolError as exc:
        print(f"preflight: {exc}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
