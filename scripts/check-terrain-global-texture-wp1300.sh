#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
osg_root=/home/kevums/.cache/openmw-ps3/wp430-final/osg
compile_flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror
    -I"${root}/platform/ps3/osg" \
    -isystem "${osg_root}/build-host/include" \
    -isystem "${osg_root}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
link_inputs=("${root}/platform/ps3/osg/OsgRenderLeafBridge.cpp"
    "${osg_root}/build-host/lib/libosgUtil.a"
    "${osg_root}/build-host/lib/libosg.a"
    "${osg_root}/build-host/lib/libOpenThreads.a"
    -lGL -pthread -ldl)
g++ "${compile_flags[@]}" \
    "${root}/tests/renderer/test_terrain_global_texture_wp1300.cpp" \
    "${link_inputs[@]}" -o /tmp/openmw-wp1300-terrain-global-texture
/tmp/openmw-wp1300-terrain-global-texture "$@"
g++ "${compile_flags[@]}" "${root}/tests/renderer/test_osg_render_leaf_bridge.cpp" \
    "${link_inputs[@]}" -o /tmp/openmw-wp1300-bridge-regression
/tmp/openmw-wp1300-bridge-regression
