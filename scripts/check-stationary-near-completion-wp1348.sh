#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" \
    -MD -MF "$output/stationary-near.o.d" -c "$root/tests/world/test_stationary_near_completion_wp1348.cpp" \
    -o "$output/stationary-near.o"
g++ "$output/stationary-near.o" -o "$output/stationary-near"
"$output/stationary-near" > "$output/stationary-near.log"
cat "$output/stationary-near.log"
