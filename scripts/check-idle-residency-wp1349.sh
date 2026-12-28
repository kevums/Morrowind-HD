#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
output="$(cd "$output" && pwd -P)"
python3 - "$root" "$output" <<'PY'
import sys
from pathlib import Path
root, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(root / 'tools'))
from prepare_idle_residency_wp1349 import source_before, host_fragments
_, before = source_before()
for name, text in host_fragments(before).items():
    (output / (name + '.inc')).write_bytes(text.encode())
PY
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" -I"$output" \
    -MD -MF "$output/idle-residency.o.d" -c "$root/tests/world/test_idle_residency_wp1349.cpp" \
    -o "$output/idle-residency.o"
g++ "$output/idle-residency.o" -o "$output/idle-residency"
"$output/idle-residency" > "$output/idle-residency.log"
cat "$output/idle-residency.log"
