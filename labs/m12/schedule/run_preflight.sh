#!/bin/sh
# Run one preflight and leave a log line that says how it ended.
cd "$(dirname "$0")/../../.." || exit 2
mkdir -p labs/m12/run
python3 labs/m12/opsgate_preflight.py \
  --lock-file labs/m12/run/preflight.lock \
  check --from-capture labs/m12/fixtures/healthy >> labs/m12/run/preflight.log 2>&1
code=$?
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) exit=$code" >> labs/m12/run/preflight.log
exit "$code"
