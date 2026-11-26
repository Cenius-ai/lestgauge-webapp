#!/usr/bin/env bash
# Non-interactive end-to-end demo of LestGauge.
# Safe to re-run: it uses a throwaway log directory under TMPDIR and never
# touches the curve_log.json that sits beside the script.
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
CLI=("$PYTHON" lestgauge.py)

DEMO_DIR="${TMPDIR:-/tmp}/lestgauge-demo"
rm -rf "$DEMO_DIR"
mkdir -p "$DEMO_DIR"
export LESTGAUGE_LOG="$DEMO_DIR/curve_log.json"

step() { printf '\n$ %s\n' "$*"; }

expect_failure() {
  # Run a command that must fail; print its one-line error and the exit code.
  local status=0
  "$@" || status=$?
  printf '[exit %s]\n' "$status"
  if [ "$status" -eq 0 ]; then
    printf 'demo: expected this command to fail\n' >&2
    return 1
  fi
}

step "lestgauge --version"
"${CLI[@]}" --version

step "lestgauge --help"
"${CLI[@]}" --help

step "lestgauge hairspring --diameter 28 --coils 12"
"${CLI[@]}" hairspring --diameter 28 --coils 12

step "printf '28\n12\n' | lestgauge hairspring        # prompted, same maths"
printf '28\n12\n' | "${CLI[@]}" hairspring

step "lestgauge hairspring --diameter 0 --coils 12   # rejected"
expect_failure "${CLI[@]}" hairspring --diameter 0 --coils 12

step "lestgauge beatrate"
"${CLI[@]}" beatrate

step "lestgauge beatrate 21600"
"${CLI[@]}" beatrate 21600

step "lestgauge beatrate 12345                       # rejected"
expect_failure "${CLI[@]}" beatrate 12345

step "lestgauge curve list                            # empty log invites the first entry"
"${CLI[@]}" curve list

step 'lestgauge curve add 1.5 "raised terminal curve"'
"${CLI[@]}" curve add 1.5 "raised terminal curve"
sleep 1

step 'lestgauge curve add 2.5 "rechecked at 240 deg amplitude"'
"${CLI[@]}" curve add 2.5 "rechecked at 240 deg amplitude"
sleep 1

step 'lestgauge curve add -0.25 "flattened the overcoil"'
"${CLI[@]}" curve add -0.25 "flattened the overcoil"

step "lestgauge curve add abc \"bad input\"               # rejected, nothing written"
expect_failure "${CLI[@]}" curve add abc "bad input"

step "lestgauge curve list                            # newest first"
"${CLI[@]}" curve list

step "cat \"\$LESTGAUGE_LOG\""
cat "$LESTGAUGE_LOG"

printf '\nDemo log: %s\n' "$LESTGAUGE_LOG"
printf 'Re-run with: bash demo.sh\n'
