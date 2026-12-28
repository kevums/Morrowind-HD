#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" \
    -MD -MF "$output/reference-census.o.d" -c "$root/tests/world/test_nearby_reference_census_wp1347.cpp" \
    -o "$output/reference-census.o"
g++ "$output/reference-census.o" -o "$output/reference-census"
"$output/reference-census" > "$output/reference-census.log"
cat "$output/reference-census.log"
