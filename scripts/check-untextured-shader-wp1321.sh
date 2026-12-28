#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
capture="${1:?Expected captured source JSON}"
output="${2:?Expected new output directory}"
expectation="${3:?Expected unknown or world-lit}"
[[ "$expectation" == unknown || "$expectation" == world-lit ]]
[[ ! -e "$output" ]]
mkdir -p -- "$output"
output="$(cd "$output" && pwd -P)"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
python3 "$root/tools/generate_untextured_shader_fixture_wp1321.py" \
    --capture "$capture" --output "$output/UntexturedShaderFixture.hpp"
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror \
    -I"$root" -I"$root/platform/ps3/osg" -I"$output" \
    -isystem "$osg/build-host/include" \
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include" \
    "$root/tests/renderer/test_osg_untextured_program_wp1321.cpp" \
    "$root/platform/ps3/osg/OsgProgramPermutation.cpp" "$root/platform/common/hash/Sha256.cpp" \
    "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a" \
    -lGL -pthread -ldl -o "$output/untextured-program"
"$output/untextured-program" "$expectation"
