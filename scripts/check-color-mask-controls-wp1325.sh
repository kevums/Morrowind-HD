#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
pipeline="${1:?Expected completed current pipeline directory}"
output="${2:?Expected new control output directory}"
[[ -x "$pipeline/pipeline" && ! -e "$output" ]]
mkdir -p -- "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" -I"$root/platform/ps3/osg"
    -I"$root/platform/ps3/renderer" -I"$root/platform/common/hash" -I"$root/platform/ps3/shader_pack"
    -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
libs=("$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a"
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl)
objects=()
for object in "$pipeline"/*.o; do
    if [[ "$(basename "$object")" != OsgLiveCullCapture.o && "$(basename "$object")" != test_untextured_pipeline_wp1322.o ]]; then
        objects+=("$object")
    fi
done
g++ "${flags[@]}" "$root/tests/renderer/test_color_mask_capture_roundtrip_wp1325.cpp" \
    "$root/platform/ps3/renderer/NativeWorldCaptureReplay.cpp" "${objects[@]}" "${libs[@]}" -o "$output/roundtrip"
"$output/roundtrip" "$output/actual-color-masks.omwps3lw"

# Recompile the old extractor against the current ABI; stale old-layout objects
# would produce a meaningless control for this packet-layout change.
git -C "$root" show 84c094d1:platform/ps3/osg/OsgRenderLeafBridge.cpp > "$output/original-leaf.cpp"
g++ "${flags[@]}" -c "$output/original-leaf.cpp" -o "$output/original-leaf.o"
objects=()
for object in "$pipeline"/*.o; do
    [[ "$(basename "$object")" == OsgRenderLeafBridge.o ]] || objects+=("$object")
done
g++ "${objects[@]}" "$output/original-leaf.o" "${libs[@]}" -o "$output/original-control"
set +e
"$output/original-control" > "$output/original-control.log" 2>&1
result=$?
set -e
[[ "$result" == 1 ]]
grep -Fq 'all source RGBA write masks reach the native resource packet' "$output/original-control.log"
printf 'WP1325_ORIGINAL_EXTRACTOR_CONTROL_PASS expected_test_exit=1 current_abi=1\n'
