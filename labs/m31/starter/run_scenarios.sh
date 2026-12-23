#!/bin/sh
# Usage: sh run_scenarios.sh DIR
# Runs `opsgate release-check` on every JSON file in DIR and prints one line each:
# the scenario name, the decision, and the exit code.
dir="$1"
if [ -z "$dir" ]; then
  echo "usage: sh run_scenarios.sh DIR" >&2
  exit 2
fi
for f in "$dir"/*.json; do
  name=$(basename "$f" .json)
  out=$(opsgate release-check --evidence "$f" 2>/dev/null)
  code=$?
  first=$(printf '%s\n' "$out" | head -1)
  [ -z "$first" ] && first="Decision: (no report)"
  printf '%-26s %-20s exit=%s\n' "$name" "${first#Decision: }" "$code"
done
