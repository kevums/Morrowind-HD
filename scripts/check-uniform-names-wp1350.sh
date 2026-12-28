#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
bash "$root/scripts/check-uniform-query-wp1339.sh" "$output"
output="$(cd "$output" && pwd -P)"
python3 - "$root" "$output" <<'PY'
from pathlib import Path
import sys
root, output = map(Path, sys.argv[1:])
source = (root / 'tests/renderer/test_uniform_query_wp1339.cpp').read_text()
assert source.count('int main()') == 1
(output / 'Wp1339Regressions.inc').write_bytes(source.replace('int main()', 'void runWp1339Regressions()').encode())
PY
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"$root" -I"$root/platform/ps3/osg" -I"$output"
    -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
objects=("$output/Sha256.o")
for name in OsgProgramPermutation OsgFiniteShaderSink OsgResourceLowering \
    OsgNativeResourceSink OsgNativeShadowHandoff OsgNativeWorldBridge OsgLiveCullCapture; do
    objects+=("$output/$name.o")
done
g++ "${flags[@]}" -MD -MF "$output/uniform-names.o.d" -c \
    "$root/tests/renderer/test_uniform_names_wp1350.cpp" -o "$output/uniform-names.o"
g++ "$output/uniform-names.o" "${objects[@]}" "$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a" \
    "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/uniform-names"
"$output/uniform-names"
printf 'WP1350_HOST_REGRESSIONS_PASS\n'
