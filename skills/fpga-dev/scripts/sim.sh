#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "usage: sim.sh <testbench.v> <source.v>..." >&2
  exit 2
fi

testbench="$1"
shift
workdir="$(mktemp -d)"
trap 'rm -rf "$workdir"' EXIT
binary="$workdir/sim.out"
log="$workdir/sim.log"

iverilog -g2012 -Wall -o "$binary" "$testbench" "$@"

if ! timeout "${SIM_TIMEOUT:-60}" vvp "$binary" | tee "$log"; then
  echo "FAIL: simulation aborted or timed out"
  exit 1
fi

if grep -Eq 'FAIL|ERROR' "$log"; then
  echo "FAIL: testbench reported errors"
  exit 1
fi

if grep -q 'PASS' "$log"; then
  echo "PASS"
  exit 0
fi

echo "FAIL: no PASS marker printed by the testbench"
exit 1
