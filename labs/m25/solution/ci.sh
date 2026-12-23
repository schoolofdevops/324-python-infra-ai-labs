#!/usr/bin/env bash
# Local CI gate: the same four checks the GitHub Actions workflow runs.
set -euo pipefail
cd "$(dirname "$0")"
BIN="${OPSGATE_VENV:-/tmp/m25-venv}/bin"

"$BIN/ruff" check src tests
"$BIN/ruff" format --check src tests
"$BIN/mypy" src
"$BIN/pytest" -q tests
echo "CI gate: PASS"
