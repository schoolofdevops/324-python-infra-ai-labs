#!/usr/bin/env python3
"""Self-check for the M26 practical gate.

Usage:
    python3 labs/m26/self_check.py --gate gpu
    python3 labs/m26/self_check.py --gate disk
    python3 labs/m26/self_check.py --gate gpu --dir path/to/another/folder

It runs YOUR command-line tool and YOUR tests against the written contract and prints a
score out of 100 plus three mandatory demonstrations. Exit code 0 means pass
(score at least 80 and all three mandatory items), 1 means not yet.
It reads your files and writes nothing into your folder.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOW = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)

GATES = {
    "gpu": {
        "dir": "gpu_gate", "module": "device_gate.py", "tests": "test_device_gate.py",
        "field": "memory_free_mib", "thr_const": "MIN_FREE_MIB", "thr": 16384,
        "age_const": "MAX_AGE_SECONDS", "age": 300,
        "ok": 20480, "edge_ok": 16384, "edge_bad": 16383,
        "sample": "sample_telemetry.json",
        "sample_expect": {"GPU-0001": "ELIGIBLE", "GPU-0002": "ELIGIBLE",
                          "GPU-0003": "INELIGIBLE", "GPU-0004": "INELIGIBLE"},
        "explain_words": ["keyerror", "unknown", "exit"],
    },
    "disk": {
        "dir": "disk_retake", "module": "disk_gate.py", "tests": "test_disk_gate.py",
        "field": "free_disk_gib", "thr_const": "MIN_FREE_GIB", "thr": 50,
        "age_const": "MAX_AGE_SECONDS", "age": 600,
        "ok": 120.5, "edge_ok": 50, "edge_bad": 49.9,
        "sample": "sample_disk.json",
        "sample_expect": {"vol-a": "ELIGIBLE", "vol-b": "ELIGIBLE",
                          "vol-c": "INELIGIBLE", "vol-d": "INELIGIBLE"},
        "explain_words": ["unknown", "ineligible", "exit"],
    },
}

SAFE_ENV = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "TERM") if k in os.environ}
SAFE_ENV["PYTHONDONTWRITEBYTECODE"] = "1"


def stamp(age_seconds):
    return (NOW - timedelta(seconds=age_seconds)).isoformat()


class Runner:
    def __init__(self, cfg, folder):
        self.cfg, self.folder = cfg, folder
        self.script = folder / cfg["module"]
        self.tmp = Path(tempfile.mkdtemp(prefix="m26-check-"))
        self.n = 0

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_raw(self, text, fmt="json", write=True):
        self.n += 1
        path = self.tmp / f"in{self.n}.json"
        if write:
            path.write_text(text)
        cmd = [sys.executable, str(self.script), str(path), "--now", NOW.isoformat(), "--format", fmt]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=10, env=SAFE_ENV, cwd=self.tmp)
        except subprocess.TimeoutExpired:
            return 99, "", "timeout"
        return p.returncode, p.stdout, p.stderr

    def run_devices(self, devices, fmt="json"):
        return self.run_raw(json.dumps({"devices": devices}), fmt)

    def statuses(self, devices):
        code, out, err = self.run_devices(devices)
        try:
            rows = json.loads(out)["devices"]
            return code, {r["id"]: r["status"] for r in rows}, rows
        except Exception:
            return code, None, None


def dev(cfg, ident="d1", value="__ok__", seen="__fresh__", drop=()):
    d = {"id": ident}
    d[cfg["field"]] = cfg["ok"] if value == "__ok__" else value
    d["observed_at"] = stamp(10) if seen == "__fresh__" else seen
    for k in drop:
        d.pop(k, None)
    return d


class Report:
    def __init__(self):
        self.cats, self.cur, self.facts = {}, None, {}

    def cat(self, name):
        self.cur = name
        self.cats[name] = []

    def case(self, label, ok, detail=""):
        self.cats[self.cur].append((label, bool(ok), detail))
        return bool(ok)


def single(r, cfg, **kw):
    code, st, _ = r.statuses([dev(cfg, **kw)])
    return code, (st or {}).get("d1")


def check_expect(rep, r, cfg, label, kw, want_code, want_status):
    code, status = single(r, cfg, **kw)
    ok = code == want_code and status == want_status
    rep.case(label, ok, f"expected exit {want_code} {want_status}, got exit {code} {status}")
    return status


def mutate(source, const, value):
    pattern = re.compile(rf"^({const}\s*=\s*)[\d.]+", re.M)
    if len(pattern.findall(source)) != 1:
        return None
    return pattern.sub(lambda m: f"{m.group(1)}{value}", source, count=1)


def run_pytest(folder, tests):
    try:
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", tests],
                           capture_output=True, text=True, timeout=180, env=SAFE_ENV, cwd=folder)
    except subprocess.TimeoutExpired:
        return 99, "timeout"
    return p.returncode, (p.stdout + p.stderr)[-300:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gate", choices=sorted(GATES), required=True)
    ap.add_argument("--dir", help="folder holding your solution (default: the lab folder for this gate)")
    args = ap.parse_args()
    cfg = GATES[args.gate]
    folder = Path(args.dir).resolve() if args.dir else HERE / cfg["dir"]
    script, tests, notes = folder / cfg["module"], folder / cfg["tests"], folder / "explanation.md"
    if not script.is_file():
        print(f"FAIL: {script} not found")
        return 1
    source = script.read_text()
    if not source.strip() or "def " not in source:
        print(f"FAIL: {cfg['module']} has no functions yet; write your solution first")
        return 1

    before = {p: p.read_bytes() for p in folder.glob("*.json")}
    r = Runner(cfg, folder)
    rep = Report()
    f, thr, age = cfg["field"], cfg["thr"], cfg["age"]
    try:
        # A. Thresholds
        rep.cat("A thresholds and boundaries")
        check_expect(rep, r, cfg, f"{f} {cfg['edge_ok']} is eligible", dict(value=cfg["edge_ok"]), 0, "ELIGIBLE")
        check_expect(rep, r, cfg, f"{f} {cfg['edge_bad']} is ineligible", dict(value=cfg["edge_bad"]), 1, "INELIGIBLE")
        check_expect(rep, r, cfg, f"{f} 0 is ineligible (a real zero is data)", dict(value=0), 1, "INELIGIBLE")
        check_expect(rep, r, cfg, f"{f} {cfg['ok']} is eligible", dict(value=cfg["ok"]), 0, "ELIGIBLE")

        # B. Unknown handling
        rep.cat("B unknown and bad evidence")
        unknown_results = []
        def unk(label, **kw):
            unknown_results.append(check_expect(rep, r, cfg, label, kw, 2, "UNKNOWN"))
        check_expect(rep, r, cfg, f"age exactly {age}s is fresh", dict(seen=stamp(age)), 0, "ELIGIBLE")
        check_expect(rep, r, cfg, "trailing Z timestamp is accepted", dict(seen=stamp(10).replace("+00:00", "Z")), 0, "ELIGIBLE")
        other = (NOW - timedelta(seconds=10)).astimezone(timezone(timedelta(hours=5, minutes=30))).isoformat()
        check_expect(rep, r, cfg, "non-UTC offset is converted before comparing", dict(seen=other), 0, "ELIGIBLE")
        unk(f"age {age + 1}s is stale", seen=stamp(age + 1))
        unk("future timestamp is rejected", seen=stamp(-1))
        unk("stale and low value is UNKNOWN, not ineligible", seen=stamp(age + 1), value=0)
        unk("missing value field", drop=(f,))
        unk("null value", value=None)
        unk("negative value", value=-1)
        unk("string value", value="20000")
        unk("boolean value", value=True)
        unk("NaN value", value=float("nan"))
        unk("naive timestamp (no timezone)", seen=(NOW - timedelta(seconds=10)).replace(tzinfo=None).isoformat())
        unk("missing timestamp", drop=("observed_at",))
        unk("timestamp that is not text", seen=12345)
        unk("garbage timestamp", seen="yesterday")

        # C. Exit precedence and invalid input
        rep.cat("C exit-code precedence and invalid input")
        e, i, u = dev(cfg, "e"), dev(cfg, "i", value=0), dev(cfg, "u", value=None)
        for label, devs, want in [("all eligible exits 0", [e, dev(cfg, "e2")], 0),
                                  ("eligible plus ineligible exits 1", [e, i], 1),
                                  ("eligible plus unknown exits 2", [e, u], 2),
                                  ("ineligible plus unknown exits 2 (2 beats 1)", [i, u], 2),
                                  ("one of each exits 2", [e, i, u], 2)]:
            code, _, _ = r.statuses(devs)
            rep.case(label, code == want, f"expected exit {want}, got {code}")
        bad_inputs = [
            ("empty device list exits 2", json.dumps({"devices": []})),
            ("not JSON exits 2", "this is not json"),
            ("top level is a list exits 2", json.dumps([e])),
            ("devices is not a list exits 2", json.dumps({"devices": {"id": "x"}})),
            ("device without an id exits 2", json.dumps({"devices": [{k: v for k, v in e.items() if k != "id"}]})),
            ("duplicate ids exit 2", json.dumps({"devices": [e, e]})),
        ]
        for label, text in bad_inputs:
            code, out, err = r.run_raw(text)
            rep.case(label + " with nothing on stdout", code == 2 and out.strip() == "",
                     f"got exit {code}, stdout {out.strip()[:40]!r}")
        code, out, err = r.run_raw("", write=False)
        rep.case("missing input file exits 2 with a message on stderr", code == 2 and out.strip() == "" and err.strip() != "",
                 f"got exit {code}")

        # D. Output
        rep.cat("D deterministic output")
        mixed = [dev(cfg, "c"), dev(cfg, "a", value=0), dev(cfg, "b")]
        code, st, rows = r.statuses(mixed)
        rep.case("JSON output is sorted by id", rows is not None and [x["id"] for x in rows] == ["a", "b", "c"], "ids not sorted")
        rep.case("each JSON row has id, status, reason", rows is not None and all(
            isinstance(x.get("reason"), str) and x["reason"] and x.get("status") in {"ELIGIBLE", "INELIGIBLE", "UNKNOWN"}
            for x in rows), "row keys or status values wrong")
        c1, o1, _ = r.run_devices(mixed)
        c2, o2, _ = r.run_devices(list(reversed(mixed)))
        rep.case("same data in a different order gives identical output", o1 == o2 and o1 != "", "outputs differ")
        code, out, _ = r.run_devices(mixed, fmt="text")
        lines = [ln for ln in out.splitlines() if ln.strip()]
        text_ok = len(lines) == 3 and all(lines[k].split()[0] == x and lines[k].split()[1] == s
                                          for k, (x, s) in enumerate([("a", "INELIGIBLE"), ("b", "ELIGIBLE"), ("c", "ELIGIBLE")]))
        rep.case("text output: one line per device, '<id> <STATUS> ...', sorted", text_ok, f"got {lines[:3]}")
        sample = folder / cfg["sample"]
        if sample.is_file():
            c, out, _ = r.run_raw(sample.read_text())
            try:
                got = {x["id"]: x["status"] for x in json.loads(out)["devices"]}
            except Exception:
                got = None
            rep.case(f"{cfg['sample']} gives the documented statuses and exit 1", got == cfg["sample_expect"] and c == 1,
                     f"got exit {c}, {got}")
        else:
            rep.case(f"{cfg['sample']} present", False, "sample file missing")
        after = {p: p.read_bytes() for p in folder.glob("*.json")}
        rep.case("input files are never modified", before == after, "a .json file in your folder changed")

        # E. Tests
        rep.cat("E your tests")
        mutants_killed = 0
        pytest_ok = tests.is_file()
        n_tests = len(re.findall(r"^\s*def test_", tests.read_text(), re.M)) if pytest_ok else 0
        if pytest_ok:
            code, tail = run_pytest(folder, cfg["tests"])
            pytest_ok = code == 0
            summary = [ln for ln in tail.splitlines() if re.search(r"\d+ (passed|failed|error)|no tests ran", ln)]
            rep.case("your tests pass on your code", pytest_ok, summary[-1].strip() if summary else f"pytest exit {code}")
        else:
            rep.case("your tests pass on your code", False, f"{cfg['tests']} not found")
        rep.case("at least 8 test functions", n_tests >= 8, f"found {n_tests}")
        mutants = [(cfg["thr_const"], thr + 1), (cfg["thr_const"], thr - 1), (cfg["age_const"], age + 1), (cfg["age_const"], age - 1)]
        for const, value in mutants:
            label = f"tests fail when {const} is changed to {value}"
            if not pytest_ok:
                rep.case(label, False, "tests must pass first")
                continue
            work = Path(tempfile.mkdtemp(prefix="m26-mutant-"))
            try:
                dest = work / "gate"
                shutil.copytree(folder, dest, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
                mutated = mutate((dest / cfg["module"]).read_text(), const, value)
                if mutated is None:
                    rep.case(label, False, f"{const} must be one top-level line like '{const} = {thr if const == cfg['thr_const'] else age}'")
                    continue
                (dest / cfg["module"]).write_text(mutated)
                code, tail = run_pytest(dest, cfg["tests"])
                killed = code == 1
                mutants_killed += killed
                rep.case(label, killed, "your tests still pass with this defect in place")
            finally:
                shutil.rmtree(work, ignore_errors=True)
    finally:
        r.close()

    # Mandatory
    text = notes.read_text().lower() if notes.is_file() else ""
    m1 = len(text.strip()) >= 200 and all(w in text for w in cfg["explain_words"])
    m2 = mutants_killed == 4
    m3 = bool(unknown_results) and all(x == "UNKNOWN" for x in unknown_results)

    score = 0.0
    for name, items in rep.cats.items():
        if name.startswith("E"):
            weights = [6, 4, 2.5, 2.5, 2.5, 2.5]
            got = sum(w for (lab, ok, _), w in zip(items, weights) if ok)
        else:
            got = 20 * sum(ok for _, ok, _ in items) / len(items)
        score += got
        print(f"[{name}] {got:.0f}/20")
        for label, ok, detail in items:
            print(f"  {'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f"  ({detail})"))
    score = round(score)
    mand = [("explain the control flow (explanation.md)", m1, f"explanation.md needs about 200+ characters and the words: {', '.join(cfg['explain_words'])}"),
            ("a test of yours catches every seeded defect", m2, f"{mutants_killed}/4 defects caught"),
            ("never report UNKNOWN as eligible, always exit 2", m3, "see section B")]
    print("Mandatory demonstrations")
    for label, ok, detail in mand:
        print(f"  {'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f"  ({detail})"))
    passed = score >= 80 and all(ok for _, ok, _ in mand)
    print(f"SCORE {score}/100")
    print(f"MANDATORY {sum(ok for _, ok, _ in mand)}/3")
    print("RESULT PASS" if passed else "RESULT NOT YET")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
