#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
bash "$root/scripts/check-untextured-pipeline-wp1322.sh" "$output"
output="$(cd "$output" && pwd -P)"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" -I"$root/platform/ps3/osg"
    -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
objects=("$output/Sha256.o")
for name in OsgRenderLeafBridge OsgProgramPermutation OsgFiniteShaderSink OsgResourceLowering \
    OsgNativeResourceSink OsgNativeShadowHandoff OsgNativeWorldBridge OsgLiveCullCapture; do
    objects+=("$output/$name.o")
done
for name in test_osg_render_leaf_bridge test_first_person_extraction_wp1329; do
    g++ "${flags[@]}" -MD -MF "$output/$name.o.d" -c "$root/tests/renderer/$name.cpp" -o "$output/$name.o"
    g++ "$output/$name.o" "${objects[@]}" "$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a" \
        "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/$name"
    "$output/$name"
done
