#!/bin/sh
# Build helper for the lab checks: start moto_server on 127.0.0.1:5714, seed it, run one
# shell snippet, stop the server. Usage: with_mock.sh [--no-seed] '<snippet>'
# Run from the repository root. Never touches anything but 127.0.0.1:5714.
SEED=1
if [ "$1" = "--no-seed" ]; then SEED=0; shift; fi
SNIPPET="$1"
LAB=labs/m14
PY="$LAB/.venv/bin/python"
[ -x "$PY" ] || { echo "no virtual environment at $LAB/.venv"; exit 3; }
if curl -s -o /dev/null --max-time 1 http://127.0.0.1:5714/; then
  echo "port 5714 is already in use: stop the mock first"; exit 3
fi
mkdir -p "$LAB/work"
env -i HOME="$HOME" PATH="$PATH" TERM=dumb LANG=C.UTF-8 AWS_SHARED_CREDENTIALS_FILE=/dev/null AWS_CONFIG_FILE=/dev/null AWS_EC2_METADATA_DISABLED=true \
  "$LAB/.venv/bin/moto_server" -H 127.0.0.1 -p 5714 > "$LAB/work/check-moto.log" 2>&1 &
MOTO=$!
trap 'kill $MOTO 2>/dev/null; wait $MOTO 2>/dev/null' EXIT
i=0
until curl -s -o /dev/null --max-time 1 http://127.0.0.1:5714/moto-api/; do
  i=$((i+1)); [ $i -gt 30 ] && { echo "mock did not start"; exit 3; }
  sleep 0.3
done
if [ $SEED = 1 ]; then "$PY" "$LAB/fixtures/seed_cloud.py" > /dev/null || exit 3; fi
env -i HOME="$HOME" PATH="$PATH" TERM=dumb LANG=C.UTF-8 AWS_SHARED_CREDENTIALS_FILE=/dev/null AWS_CONFIG_FILE=/dev/null AWS_EC2_METADATA_DISABLED=true PY="$PY" sh -c "$SNIPPET"
