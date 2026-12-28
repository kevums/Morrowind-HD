#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
bash "$root/scripts/check-first-person-extraction-wp1329.sh" "$output"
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
libs=("$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a"
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl)
g++ "${flags[@]}" -MD -MF "$output/cache-test.o.d" -c \
    "$root/tests/renderer/test_primitive_validation_wp1337.cpp" -o "$output/cache-test.o"
g++ "$output/cache-test.o" "${objects[@]}" "${libs[@]}" -o "$output/cache-test"
"$output/cache-test"
python3 - "$root" "$output" <<'PY'
from pathlib import Path
import sys
root, output = map(Path, sys.argv[1:])
source = (root / 'tests/renderer/test_first_person_extraction_wp1329.cpp').read_text()
edits = {
    '#include "OsgRenderLeafBridge.hpp"': '#include "OsgRenderLeafBridge.hpp"\n#include "OsgPrimitiveValidationCache.hpp"',
    'geometry->addPrimitiveSet(new osg::DrawArrays(GL_TRIANGLES, 0, 3));':
        'const unsigned short indices[] { 0, 1, 2 };\n            geometry->addPrimitiveSet(new osg::DrawElementsUShort(GL_TRIANGLES, 3, indices));',
    'Bridge::ExtractionStats run(bool withTargets = true)':
        'Bridge::PrimitiveValidationCache validation;\n        Bridge::ExtractionStats run(bool withTargets = true)',
    'return Bridge::extractRenderBin(*stage, *state, previous, sink, nullptr, &context);':
        'return Bridge::extractRenderBinCached(*stage, *state, previous, sink, validation, nullptr, &context);',
}
for before, after in edits.items():
    assert source.count(before) == 1, before
    source = source.replace(before, after)
(output / 'cached-hands.cpp').write_text(source)
PY
g++ "${flags[@]}" -MD -MF "$output/cached-hands.o.d" -c "$output/cached-hands.cpp" -o "$output/cached-hands.o"
g++ "$output/cached-hands.o" "${objects[@]}" "${libs[@]}" -o "$output/cached-hands"
"$output/cached-hands"
printf 'WP1337_HOST_REGRESSIONS_PASS\n'
