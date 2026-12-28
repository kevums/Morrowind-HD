#!/usr/bin/env bash
set -euo pipefail
original="${1:?Expected completed WP1322 host pipeline directory}"
current="${2:?Expected completed WP1323 host pipeline directory}"
output="${3:?Expected new output directory}"
[[ -x "$original/pipeline" && -x "$current/pipeline" && ! -e "$output" ]]
mkdir -p -- "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
objects=("$current/test_untextured_pipeline_wp1322.o" "$original/Sha256.o")
for name in OsgRenderLeafBridge OsgProgramPermutation OsgFiniteShaderSink OsgResourceLowering \
    OsgNativeResourceSink OsgNativeShadowHandoff OsgNativeWorldBridge OsgLiveCullCapture; do
    objects+=("$original/$name.o")
done
libs=("$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a")
sha256sum "${objects[@]}" "${libs[@]}" > "$output/inputs.sha256"
g++ "${objects[@]}" "${libs[@]}" -lGL -pthread -ldl -o "$output/original-pipeline"
set +e
"$output/original-pipeline" > "$output/run.log" 2>&1
status=$?
set -e
cat "$output/run.log"
[[ "$status" == 1 ]]
grep -Fxq 'requirement failed: vertex colors cannot modulate an untextured material whose source ignores them' "$output/run.log"
sha256sum -c "$output/inputs.sha256" > "$output/input-recheck.log"
printf 'WP1323_ORIGINAL_PIPELINE_NEGATIVE_CONTROL_PASS exit=1 expected_vertex_color_failure=1 inputs_unchanged=1\n'
