#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" \
    -isystem "$osg/build-host/include" \
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include" \
    -MD -MF "$output/image-copy.o.d" -c "$root/tests/renderer/test_image_copy_allocation_wp1341.cpp" \
    -o "$output/image-copy.o"
wraps=()
for name in malloc _Znwm _Znam calloc realloc memalign; do wraps+=("-Wl,--wrap=$name"); done
g++ "$output/image-copy.o" "${wraps[@]}" "$osg/build-host/lib/libosg.a" \
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/image-copy"
"$output/image-copy" > "$output/image-copy.log"
grep -F 'WP1341_OSG_RGBA_COPY_REPRODUCED' "$output/image-copy.log"
[[ "$(grep -c 'kind=malloc .*bytes=5116608 ' "$output/image-copy.log")" == 2 ]]
printf 'WP1341_OSG_IMAGE_COPY_HOST_PASS\n'
