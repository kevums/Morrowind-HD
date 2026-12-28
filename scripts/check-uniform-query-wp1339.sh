#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
bash "$root/scripts/check-leaf-phases-wp1338.sh" "$output"
output="$(cd "$output" && pwd -P)"
python3 - "$root" "$output" <<'PY'
from pathlib import Path
import hashlib, json, sys
root, output = map(Path, sys.argv[1:])
manifest = json.loads((root / 'reports/renderer/wp1339-uniform-query-source-v1.json').read_bytes())
name = 'platform/ps3/osg/OsgRenderLeafBridge.cpp'
path = root / manifest['before_snapshot_root'] / name
assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest['before_source_sha256'][name]
source = path.read_text()
start = source.index('        const osg::Uniform* resolvedUniform(osg::State& state, const char* name)')
end = source.index('\n        void copyMatrix(', start)
legacy = source[start:end].replace('resolvedUniform', 'legacyResolvedUniform', 1)
(output / 'LegacyUniformLookup.hpp').write_text(legacy)
PY
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" -I"$root/platform/ps3/osg" -I"$output"
    -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
objects=("$output/Sha256.o")
# The focused test includes the production leaf source directly.
for name in OsgProgramPermutation OsgFiniteShaderSink OsgResourceLowering \
    OsgNativeResourceSink OsgNativeShadowHandoff OsgNativeWorldBridge OsgLiveCullCapture; do
    objects+=("$output/$name.o")
done
libs=("$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a"
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl)
g++ "${flags[@]}" -MD -MF "$output/uniform-test.o.d" -c \
    "$root/tests/renderer/test_uniform_query_wp1339.cpp" -o "$output/uniform-test.o"
g++ "$output/uniform-test.o" "${objects[@]}" "${libs[@]}" -o "$output/uniform-test"
"$output/uniform-test"
printf 'WP1339_HOST_REGRESSIONS_PASS\n'
