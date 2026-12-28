#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" \
    -isystem "$osg/build-host/include" \
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include" \
    -MD -MF "$output/cpu-image.o.d" -c "$root/tests/renderer/test_cpu_image_memory_wp1344.cpp" \
    -o "$output/cpu-image.o"
g++ "$output/cpu-image.o" "$osg/build-host/lib/libosg.a" \
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/cpu-image"
"$output/cpu-image" > "$output/cpu-image.log"
grep -F 'WP1344_CPU_IMAGE_HOST_PASS' "$output/cpu-image.log"
