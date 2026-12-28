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
    -MD -MF "$output/rgba-copy.o.d" -c "$root/tests/renderer/test_rgba_image_copy_wp1342.cpp" \
    -o "$output/rgba-copy.o"
wraps=()
for name in malloc _Znwm _Znam calloc realloc memalign; do wraps+=("-Wl,--wrap=$name"); done
g++ "$output/rgba-copy.o" "${wraps[@]}" "$osg/build-host/lib/libosg.a" \
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/rgba-copy"
"$output/rgba-copy" > "$output/rgba-copy.log"
grep -F 'WP1342_RGBA_COPY_HOST_PASS' "$output/rgba-copy.log"
[[ "$(grep -c 'kind=malloc .*bytes=5116608 ' "$output/rgba-copy.log")" == 2 ]]
