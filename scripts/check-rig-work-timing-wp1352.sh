#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
output="$(cd "$output" && pwd -P)"
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" \
    -MD -MF "$output/rig-work.o.d" -c "$root/tests/renderer/test_rig_work_timing_wp1352.cpp" \
    -o "$output/rig-work.o"
g++ "$output/rig-work.o" -o "$output/rig-work"
"$output/rig-work" | tee "$output/rig-work.log"
