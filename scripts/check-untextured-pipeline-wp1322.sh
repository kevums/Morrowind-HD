#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p -- "$output"
output="$(cd "$output" && pwd -P)"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
python3 "$root/tools/generate_untextured_shader_fixture_wp1321.py" \
    --capture "$root/reports/renderer/wp1321-untextured-shader-source.json" --output "$output/UntexturedShaderFixture.hpp"
python3 "$root/tools/generate_particle_shader_fixture_wp1319.py" \
    --capture "$root/reports/renderer/wp1318-particle-shader-source-comparison.json" --output "$output/ParticleShaderFixture.hpp"
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" -I"$root/platform/ps3/osg" -I"$output"
    -I"$root/platform/ps3/renderer" -I"$root/platform/common/hash" -I"$root/platform/ps3/shader_pack"
    -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
sources=("$root/tests/renderer/test_untextured_pipeline_wp1322.cpp" "$root/platform/common/hash/Sha256.cpp")
for name in OsgRenderLeafBridge OsgProgramPermutation OsgFiniteShaderSink OsgResourceLowering \
    OsgNativeResourceSink OsgNativeShadowHandoff OsgNativeWorldBridge OsgLiveCullCapture; do
    sources+=("$root/platform/ps3/osg/$name.cpp")
done
objects=()
for source in "${sources[@]}"; do
    object="$output/$(basename "${source%.cpp}").o"
    g++ "${flags[@]}" -MD -MF "$object.d" -c "$source" -o "$object"
    objects+=("$object")
done
g++ "${objects[@]}" "$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a" \
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/pipeline"
"$output/pipeline"
