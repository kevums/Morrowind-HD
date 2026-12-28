#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
pipeline="${1:?Expected completed WP1322 pipeline build}"
output="${2:?Expected new output directory}"
[[ -x "$pipeline/pipeline" && ! -e "$output" ]]
mkdir -p -- "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" -I"$root/platform/ps3/osg"
    -I"$root/platform/ps3/shader_pack"
    -I/home/kevums/.cache/openmw-ps3/wp1301-host-tests/tests/renderer/generated
    -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
libs=("$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a"
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl)
for name in osg_render_leaf_bridge terrain_global_texture_wp1300; do
    g++ "${flags[@]}" "$root/tests/renderer/test_$name.cpp" "$pipeline/OsgRenderLeafBridge.o" \
        "${libs[@]}" -o "$output/$name"
    "$output/$name"
done
g++ "${flags[@]}" "$root/tests/renderer/test_osg_program_permutation.cpp" \
    "$pipeline/OsgProgramPermutation.o" "$pipeline/OsgFiniteShaderSink.o" "$pipeline/Sha256.o" \
    "${libs[@]}" -o "$output/program-mapping"
"$output/program-mapping"
bash "$root/scripts/check-additive-particle-fog-wp1319.sh" candidate "$output/particle-fog"
printf 'WP1322_RENDERER_REGRESSIONS_PASS\n'
