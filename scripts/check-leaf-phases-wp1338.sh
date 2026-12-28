#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
bash "$root/scripts/check-primitive-validation-wp1337.sh" "$output"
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
g++ "${flags[@]}" -MD -MF "$output/phase-test.o.d" -c \
    "$root/tests/renderer/test_leaf_phases_wp1338.cpp" -o "$output/phase-test.o"
g++ "$output/phase-test.o" "${objects[@]}" "${libs[@]}" -o "$output/phase-test"
"$output/phase-test"
python3 - "$output" <<'PY'
from pathlib import Path
import sys
output = Path(sys.argv[1])
source = (output / 'cached-hands.cpp').read_text()
before = 'return Bridge::extractRenderBinCached(*stage, *state, previous, sink, validation, nullptr, &context);'
after = '''Bridge::LeafPhaseTotals phases;
            const auto result = Bridge::extractRenderBinCached(*stage, *state, previous, sink, validation, nullptr, &context, &phases);
            std::uint64_t sum = 0;
            for (const auto usecs : phases.usecs) sum += usecs;
            require(phases.valid && phases.active == 0 && phases.leaves == result.leavesVisited
                && sum == phases.totalUsecs, "timed hand extraction closes and partitions every visit");
            return result;'''
assert source.count(before) == 1
source = '#include "OsgLeafPhaseTiming.hpp"\n' + source.replace(before, after)
(output / 'timed-hands.cpp').write_text(source)
PY
g++ "${flags[@]}" -MD -MF "$output/timed-hands.o.d" -c "$output/timed-hands.cpp" -o "$output/timed-hands.o"
g++ "$output/timed-hands.o" "${objects[@]}" "${libs[@]}" -o "$output/timed-hands"
"$output/timed-hands"
printf 'WP1338_HOST_REGRESSIONS_PASS\n'
