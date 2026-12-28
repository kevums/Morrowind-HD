#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
output="$(cd "$output" && pwd -P)"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" \
    -isystem "$osg/build-host/include" \
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include" \
    -MD -MF "$output/viewer-stats.o.d" -c "$root/tests/renderer/test_viewer_traversal_stats_wp1351.cpp" \
    -o "$output/viewer-stats.o"
g++ "$output/viewer-stats.o" "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a" \
    -lGL -pthread -ldl -o "$output/viewer-stats"
"$output/viewer-stats" | tee "$output/viewer-stats.log"
