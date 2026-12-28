#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
mode="${1:?Expected original-control or candidate}"
output="${2:?Expected a new output directory}"
[[ "${mode}" == original-control || "${mode}" == candidate ]]
[[ ! -e "${output}" ]]
mkdir -p -- "${output}"
output="$(cd "${output}" && pwd -P)"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
python3 "${root}/tools/generate_particle_shader_fixture_wp1319.py" \
    --capture "${root}/reports/renderer/wp1318-particle-shader-source-comparison.json" \
    --output "${output}/ParticleShaderFixture.hpp"
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"${root}" \
    -I"${root}/platform/ps3/osg" -I"${output}" \
    -isystem "${osg}/build-host/include" \
    -isystem "${osg}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
g++ "${flags[@]}" "${root}/tests/renderer/test_osg_particle_programs_wp1319.cpp" \
    "${root}/platform/ps3/osg/OsgProgramPermutation.cpp" "${root}/platform/common/hash/Sha256.cpp" \
    "${osg}/build-host/lib/libosg.a" "${osg}/build-host/lib/libOpenThreads.a" \
    -lGL -pthread -ldl -o "${output}/particle-programs"
if [[ "${mode}" == original-control ]]; then
    "${output}/particle-programs" --expect-unmapped-fire
else
    "${output}/particle-programs"
fi
g++ "${flags[@]}" "${root}/tests/renderer/test_world_fragment_state.cpp" -o "${output}/world-fragment-state"
"${output}/world-fragment-state"
printf 'WP1319_HOST_CHECK_PASS mode=%s\n' "${mode}"
