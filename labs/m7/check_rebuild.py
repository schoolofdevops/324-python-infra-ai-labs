"""Verification and UNKNOWN-host trace harness for labs/m7/rebuild_classify.py."""

import copy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fleet_fixtures import FLEET_12
from fleet_script import render_report, summarize_fleet

try:
    from rebuild_classify import classify_host
except Exception as exc:
    print(f"REBUILD_IMPORT_ERROR: {type(exc).__name__}: {exc}")
    sys.exit(1)

if not getattr(classify_host, "__doc__", None):
    print("FAIL: classify_host is missing a docstring")
    sys.exit(1)

if classify_host.__annotations__.get("return") is not str:
    print("FAIL: classify_host is missing -> str return type annotation")
    sys.exit(1)

cases: list[tuple[object, dict[str, float], str]] = [
    (64.0, {}, "OK"),
    (25.0, {}, "OK"),
    (24.9, {}, "WARN"),
    (18.5, {}, "WARN"),
    (10.0, {}, "WARN"),
    (9.9, {}, "CRITICAL"),
    (0.0, {}, "CRITICAL"),
    (None, {}, "UNKNOWN"),
    (-1.0, {}, "UNKNOWN"),
    (False, {}, "UNKNOWN"),
    (28.0, {"warn_gib": 30.0}, "WARN"),
]

for raw_val, kwargs, expected in cases:
    probe_host: dict[str, object] = {
        "hostname": "gpu-host-01",
        "rack": "R01",
        "free_disk_gib": raw_val,
    }
    before = copy.deepcopy(probe_host)
    observed = classify_host(probe_host, **kwargs)
    assert observed == expected, f"free_disk_gib={raw_val!r} kwargs={kwargs}: expected {expected}, got {observed}"
    assert probe_host == before, f"classify_host mutated input dict for {raw_val!r}"

print(f"ALL_REBUILD_ASSERTIONS_PASSED ({len(cases)} boundary & contract checks)")

unknown_host = copy.deepcopy(FLEET_12[2])  # gpu-host-03 (free_disk_gib=None on R01)
snapshot = copy.deepcopy(unknown_host)

step1_status = classify_host(unknown_host)
step2_summary = summarize_fleet([unknown_host])
step3_report = render_report(step2_summary)

assert step1_status == "UNKNOWN"
assert step2_summary["overall_status"] == "DEGRADED"
assert step2_summary["rack_by_status"]["R01"]["UNKNOWN"] == 1
assert step2_summary["bottom_three"] == []
assert "R01: 1/4 unhealthy (WARN=0, CRITICAL=0, UNKNOWN=1)" in step3_report
assert "Bottom 3 hosts by free disk space: none" in step3_report
assert unknown_host == snapshot

print(f"Step 1 classify_host({unknown_host['hostname']}) -> {step1_status}")
print(
    f"Step 2 summarize_fleet -> overall={step2_summary['overall_status']} "
    f"r01_unknown={step2_summary['rack_by_status']['R01']['UNKNOWN']} "
    f"bottom_three={step2_summary['bottom_three']}"
)
print(f"Step 3 render_report last line -> {step3_report.splitlines()[-1]}")
print(f"TRACE_UNKNOWN_HOST_OK (caller_unchanged={unknown_host == snapshot})")
