#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" \
    -MD -MF "$output/trace-test.o.d" -c "$root/tests/renderer/test_large_alloc_trace_wp1341.cpp" \
    -o "$output/trace-test.o"
g++ "$output/trace-test.o" -o "$output/trace-test"
"$output/trace-test" > "$output/trace-test.log"
grep -F 'WP1341_FORWARDING_AND_TRACE_BOUND_PASS' "$output/trace-test.log"
[[ "$(grep -c 'event=begin' "$output/trace-test.log")" == 64 ]]
[[ "$(grep -c 'event=end' "$output/trace-test.log")" == 63 ]]
printf 'WP1341_HOST_TRACE_PASS\n'
