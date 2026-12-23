# Merge packet: capacity evaluator hardening

## Spec
spec.md: UNKNOWN for missing, negative, future-dated or stale readings. A real 0.0 is CRITICAL.

## Baseline tests
python -m pytest -q passed before the agent patch (8 tests).

## Agent diff
Patch A changed src/capcheck/capacity.py and added tests/test_capacity_agent.py. Patch B changed src/capcheck/cli.py.

## Review notes
Patch A passed its own tests and the mock-server tests but returned OK for a reading 5 seconds in the future. Fixed by hand in commit 1581bc4.
Patch B turned --free-disk-gib 0 into UNKNOWN because of a truthiness check (free_disk_gib or None). Rejected and reverted in commit 7360ace.

## Verification log
Unit and mock-server tests: pass. CLI smoke (exit codes 0, 1, 2): pass. Withheld fixtures: pass. Clean virtualenv install: pass.

## Decision
Merge patch A with the hand fix. Do not merge patch B.

## Rollback
git revert --no-edit 1581bc4

## Rejected agent suggestion
test_exactly_ten_gib_is_warn: redundant. The 10.0 boundary is already covered by test_disk_bands in tests/test_capacity.py.
