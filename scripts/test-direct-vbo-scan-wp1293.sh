#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
osg_root="/home/kevums/.cache/openmw-ps3/wp430-final/osg"
source_root="${osg_root}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db"
host_build="${osg_root}/build-host"
geometry_source="${OPENMW_PS3_WP1293_GEOMETRY_SOURCE:-${source_root}/src/osg/Geometry.cpp}"
output="${OPENMW_PS3_WP1293_HOST_OUTPUT:-${root}/artifacts/diagnostics/wp1293-direct-vbo-host-v2}"
case "${output}" in "${root}"/artifacts/diagnostics/*) ;; *) exit 1 ;; esac
[[ ! -e "${output}" ]] || { printf 'WP1293 host output already exists\n' >&2; exit 1; }
[[ "$(sha256sum "${geometry_source}" | cut -d' ' -f1)" == "367261ace0f3ebf633a80e4a5c688c052dd9b18af31bb292427702db0888626a" ]]
mkdir -p "${output}/source/src/osg"
cp "${geometry_source}" "${output}/source/src/osg/Geometry.cpp"
git -C "${root}" apply --check --recount --directory="${output#${root}/}/source" "${root}/overlays/openscenegraph-3.6.5/wp1293-ps3-direct-vbo-array-scan.patch"
git -C "${root}" apply --recount --directory="${output#${root}/}/source" "${root}/overlays/openscenegraph-3.6.5/wp1293-ps3-direct-vbo-array-scan.patch"
grep -Fq 'WP1293: preserve getArrayList' "${output}/source/src/osg/Geometry.cpp"
includes=(-DOSG_LIBRARY_STATIC -I"${host_build}/include" -I"${source_root}/include" -isystem "${osg_root}/khronos-headers")
flags=(-std=gnu++20 -O2 -ffunction-sections -fdata-sections)
/usr/bin/c++ "${includes[@]}" "${flags[@]}" -c "${root}/tests/renderer/test_wp1293_direct_vbo_scan.cpp" -o "${output}/test.o"
for variant in control direct; do
    defines=()
    [[ "${variant}" != direct ]] || defines=(-D__PSL1GHT__)
    /usr/bin/c++ "${includes[@]}" "${flags[@]}" "${defines[@]}" \
        -c "${output}/source/src/osg/Geometry.cpp" -o "${output}/Geometry-${variant}.o"
    /usr/bin/c++ -Wl,--gc-sections "${output}/test.o" "${output}/Geometry-${variant}.o" \
        "${osg_root}/contract-host/platform/ps3/deps/CMakeFiles/openmw_ps3_osg_probe.dir/OsgFrontendGlShim.cpp.o" \
        -Wl,--start-group "${host_build}/lib/libosgUtil.a" "${host_build}/lib/libosg.a" \
        "${host_build}/lib/libOpenThreads.a" -Wl,--end-group -ldl -lm -pthread -o "${output}/test-${variant}"
    "${output}/test-${variant}" "${variant}" | tee "${output}/${variant}.json"
done
