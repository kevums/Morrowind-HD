#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
work_root="${OPENMW_PS3_OSG_COMPONENTS_WORK_ROOT:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp425-osg-components}"
osg_work="${work_root}/osg"
source_dir="${osg_work}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db"
host_build="${osg_work}/build-host"
ppu_build="${osg_work}/build-ppu"
header_root="${osg_work}/khronos-headers"
prefix="${work_root}/prefix-ppu"
host_contract="${work_root}/contract-host"
sanitize_contract="${work_root}/contract-host-sanitize"
ppu_contract="${work_root}/contract-ppu"
overlay="${root}/overlays/openscenegraph-3.6.5/wp425-cell-osg-components.patch"
expected_hash="8bb55f1a43c754ee"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/ppu/bin:${PS3DEV}/bin:${PATH}"

if [[ "${work_root}" == *' '* ]]; then
    printf 'WP-425 work root must not contain spaces: %s\n' "${work_root}" >&2
    exit 2
fi
mkdir -p "${work_root}"

pthread_prefix="${OPENMW_PS3_OSG_PTHREAD_PREFIX:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp395-final/pthread-prefix}"
gthread_library="${OPENMW_PS3_OSG_GTHREAD_LIBRARY:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp395-final/supplement/libopenmw_ps3_gthread.a}"
for required in \
    "${pthread_prefix}/include/pthread.h" \
    "${pthread_prefix}/lib/libpthread.a" \
    "${gthread_library}"; do
    [[ -s "${required}" ]] || {
        printf 'Missing WP-395 prerequisite: %s\n' "${required}" >&2
        exit 1
    }
done

# Reuse the certified WP-420 workflow to create a clean exact source, apply
# its overlay, and validate the core osg/osgUtil/OpenThreads front end first.
OPENMW_PS3_OSG_WORK_ROOT="${osg_work}" \
OPENMW_PS3_OSG_PTHREAD_PREFIX="${pthread_prefix}" \
OPENMW_PS3_OSG_GTHREAD_LIBRARY="${gthread_library}" \
OPENMW_PS3_OSG_STAGE_DIR="${root}/build/wp425-wp420-prerequisite-rpcs3" \
    bash "${root}/scripts/test-osg-wp420.sh"

printf '%s  %s\n' \
    '3fbfd68309b5bd9b2d8428e34904f04c570a8282dcc2eaa8b53d022f0cf7f4ee' \
    "${overlay}" | sha256sum --check --status
[[ "$(stat --format='%s' "${overlay}")" == '2682' ]]
if git -C "${source_dir}" apply --check "${overlay}" 2>/dev/null; then
    git -C "${source_dir}" apply "${overlay}"
elif git -C "${source_dir}" apply --reverse --check "${overlay}" 2>/dev/null; then
    :
else
    printf 'WP-425 OSG overlay is neither cleanly applicable nor already applied\n' >&2
    exit 1
fi
grep -Fq 'defined(__PSL1GHT__)' "${source_dir}/src/osgDB/DynamicLibrary.cpp"
grep -Fq '#define PATH_MAX 1024' "${source_dir}/src/osgDB/FileNameUtils.cpp"
grep -Fq 'defined(__PSL1GHT__) ||' "${source_dir}/src/osgDB/FileUtils.cpp"

components=(
    OpenThreads osg osgUtil osgAnimation osgDB osgGA osgFX osgParticle
    osgText osgShadow osgSim osgViewer
)
cmake --build "${host_build}" --target "${components[@]}" --parallel "${jobs}"
cmake --build "${ppu_build}" --target "${components[@]}" --parallel "${jobs}"

component_vars=(ANIMATION DB GA FX PARTICLE TEXT UTIL SHADOW SIM VIEWER)
component_libs=(osgAnimation osgDB osgGA osgFX osgParticle osgText osgUtil osgShadow osgSim osgViewer)
host_args=()
ppu_args=()
for index in "${!component_vars[@]}"; do
    variable="${component_vars[index]}"
    library="${component_libs[index]}"
    host_archive="${host_build}/lib/lib${library}.a"
    ppu_archive="${ppu_build}/lib/lib${library}.a"
    [[ -s "${host_archive}" && -s "${ppu_archive}" ]] || {
        printf 'Missing OSG component archive: %s / %s\n' \
            "${host_archive}" "${ppu_archive}" >&2
        exit 1
    }
    host_args+=("-DOPENMW_PS3_OSG_${variable}_LIBRARY=${host_archive}")
    ppu_args+=("-DOPENMW_PS3_OSG_${variable}_LIBRARY=${ppu_archive}")
done

mkdir -p "${prefix}/include" "${prefix}/lib"
cmake -E copy_directory "${source_dir}/include" "${prefix}/include"
cmake -E copy_directory "${ppu_build}/include" "${prefix}/include"
for library in "${components[@]}"; do
    archive="${ppu_build}/lib/lib${library}.a"
    [[ -s "${archive}" ]]
    cmake -E copy "${archive}" "${prefix}/lib"
done

cmake -S "${root}" -B "${host_contract}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_OSG_COMPONENTS_PROBE=ON \
    -DOPENMW_PS3_OSG_INCLUDE_DIR="${source_dir}/include" \
    -DOPENMW_PS3_OSG_GENERATED_INCLUDE_DIR="${host_build}/include" \
    -DOPENMW_PS3_OSG_GL_INCLUDE_DIR="${header_root}" \
    -DOPENMW_PS3_OSG_LIBRARY="${host_build}/lib/libosg.a" \
    -DOPENMW_PS3_OPENTHREADS_LIBRARY="${host_build}/lib/libOpenThreads.a" \
    "${host_args[@]}"
cmake --build "${host_contract}" --target openmw_ps3_osg_components_probe \
    --parallel "${jobs}"
ctest --test-dir "${host_contract}" --output-on-failure \
    -R '^osg_components_contract$'

host_probe="${host_contract}/platform/ps3/deps/openmw_ps3_osg_components_probe"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" \
    | tee "${host_contract}/openmw_ps3_osg_components_probe.txt"
grep -Fq 'osg_components passed=1 animation=1 database=1 event=1' \
    <<< "${host_result}"
grep -Fq 'shadow=1 simulation=1 viewer=1 static_loader=1' \
    <<< "${host_result}"
grep -Fq 'gl_calls=0 api_errors=0' <<< "${host_result}"
grep -Fq "hash=${expected_hash}" <<< "${host_result}"

cmake -S "${root}" -B "${sanitize_contract}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Release \
    '-DCMAKE_C_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_CXX_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_EXE_LINKER_FLAGS=-fsanitize=address,undefined' \
    -DOPENMW_PS3_BUILD_OSG_COMPONENTS_PROBE=ON \
    -DOPENMW_PS3_OSG_INCLUDE_DIR="${source_dir}/include" \
    -DOPENMW_PS3_OSG_GENERATED_INCLUDE_DIR="${host_build}/include" \
    -DOPENMW_PS3_OSG_GL_INCLUDE_DIR="${header_root}" \
    -DOPENMW_PS3_OSG_LIBRARY="${host_build}/lib/libosg.a" \
    -DOPENMW_PS3_OPENTHREADS_LIBRARY="${host_build}/lib/libOpenThreads.a" \
    "${host_args[@]}"
cmake --build "${sanitize_contract}" --parallel "${jobs}"
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1 \
    ctest --test-dir "${sanitize_contract}" --output-on-failure

cmake -S "${root}" -B "${ppu_contract}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_OSG_COMPONENTS_PROBE=ON \
    -DOPENMW_PS3_OSG_INCLUDE_DIR="${source_dir}/include" \
    -DOPENMW_PS3_OSG_GENERATED_INCLUDE_DIR="${ppu_build}/include" \
    -DOPENMW_PS3_OSG_GL_INCLUDE_DIR="${header_root}" \
    -DOPENMW_PS3_OSG_LIBRARY="${ppu_build}/lib/libosg.a" \
    -DOPENMW_PS3_OPENTHREADS_LIBRARY="${ppu_build}/lib/libOpenThreads.a" \
    -DOPENMW_PS3_GTHREAD_INCLUDE_DIR="${root}/platform/ps3/toolchain" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY="${gthread_library}" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a" \
    "${ppu_args[@]}"
cmake --build "${ppu_contract}" --target openmw_ps3_osg_components_probe \
    --parallel "${jobs}"

ppu_probe="${ppu_contract}/platform/ps3/deps/openmw_ps3_osg_components_probe.elf"
size_file="${ppu_contract}/openmw_ps3_osg_components_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" | tee "${size_file}"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${size_file}")"
ppu_total="$(awk 'NR == 2 { print $4 }' "${size_file}")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 524288 ]]
[[ "${ppu_total}" =~ ^[0-9]+$ && "${ppu_total}" -lt 6291456 ]]

OPENMW_PS3_OSG_COMPONENTS_BUILD_DIR="${ppu_contract}" \
OPENMW_PS3_OSG_COMPONENTS_STAGE_DIR="${root}/build/wp425-components-rpcs3" \
    bash "${root}/scripts/package-osg-components-probe.sh"

hash_inputs=("${overlay}" "${host_probe}" "${ppu_probe}")
for build in "${host_build}" "${ppu_build}"; do
    for library in "${components[@]}"; do
        hash_inputs+=("${build}/lib/lib${library}.a")
    done
done
sha256sum "${hash_inputs[@]}" | tee "${work_root}/wp425-sha256.txt"

printf '%s\n' \
    'WP-425 complete OpenMW OSG component contract passed:' \
    '  source: OpenSceneGraph 3.6.5 commit a827840baf0786d72e11ac16d5338a4ee25779db' \
    '  surface: 10 OpenMW nodekits + core osg + OpenThreads, static host/Cell' \
    "  host semantic hash: ${expected_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  PPU total: ${ppu_total} bytes" \
    "  Cell prefix: ${prefix}" \
    "  RPCS3-ready stage: ${root}/build/wp425-components-rpcs3"
