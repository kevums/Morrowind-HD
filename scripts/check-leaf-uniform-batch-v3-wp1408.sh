#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
source_root="$root/artifacts/diagnostics/wp1408-leaf-uniform-batch-source-v3"
[[ ! -e "$output" ]]
mkdir -p "$output"
output="$(cd "$output" && pwd -P)"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
flags=(-std=c++20 -Wall -Wextra -Wpedantic -Werror -I"$source_root"
    -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
libs=("$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a"
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl)
g++ "${flags[@]}" -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer \
    -MD -MF "$output/sanitized.d" "$root/tests/renderer/test_leaf_uniform_batch_v3_wp1408.cpp" \
    "${libs[@]}" -o "$output/sanitized"
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 "$output/sanitized" 2>&1 | tee "$output/sanitized.out"
g++ "${flags[@]}" -O2 -MD -MF "$output/benchmark.d" \
    "$root/tests/renderer/test_leaf_uniform_batch_v3_wp1408.cpp" "${libs[@]}" -o "$output/benchmark"
"$output/benchmark" timing 2>&1 | tee "$output/benchmark.out"
printf 'WP1408_HOST_COMPLETE\n'
