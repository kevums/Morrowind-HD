#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
osg_commit="a827840baf0786d72e11ac16d5338a4ee25779db"
osg_archive="${root}/vendor-cache/OpenSceneGraph-${osg_commit}.tar.gz"
osg_url="https://github.com/openscenegraph/OpenSceneGraph/archive/${osg_commit}.tar.gz"
osg_bytes="5783343"
osg_sha256="8f6897a3831464981796269c5536fe64ffb55842c4a159e1b441738e432b8994"
osg_sha512="a68a71bc1f549566c5bf675cd16541542e25feb2185539be2f040ad47ad504673f8c5d9ea53b63c30155f7703059a26b1b7669df4551ffd9ada3f859c24053d4"
opengl_registry_commit="e8f7cd0e35ac8d6f5667a021ff83d04b1fec41ef"
egl_registry_commit="3d7796b3721d93976b6bfe536aa97bbc4bce8667"
glcore_url="https://raw.githubusercontent.com/KhronosGroup/OpenGL-Registry/${opengl_registry_commit}/api/GL/glcorearb.h"
khrplatform_url="https://raw.githubusercontent.com/KhronosGroup/EGL-Registry/${egl_registry_commit}/api/KHR/khrplatform.h"
glcore_bytes="434366"
glcore_sha256="65fae555a8b3b5709099837001e0c14228b3e45651e2d0fa2ad22649833921e1"
khrplatform_bytes="11131"
khrplatform_sha256="7b1e01aaa7ad8f6fc34b5c7bdf79ebf5189bb09e2c4d2e79fc5d350623d11e83"
expected_semantic_hash="2f95093b69e2ce68"
overlay="${root}/overlays/openscenegraph-3.6.5/wp420-cell-osg-frontend.patch"
work_root="${OPENMW_PS3_OSG_WORK_ROOT:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp420-osg-3.6.5}"
source_root="${work_root}/source"
source_dir="${source_root}/OpenSceneGraph-${osg_commit}"
header_root="${work_root}/khronos-headers"
host_marker="${work_root}/libOpenMWPS3GLFrontEnd-host.a"
ppu_marker="${work_root}/libOpenMWPS3GLFrontEnd-ppu.a"
host_build="${work_root}/build-host"
ppu_build="${work_root}/build-ppu"
host_contract_build="${work_root}/contract-host"
ppu_contract_build="${work_root}/contract-ppu"
gthread_work_root="${OPENMW_PS3_GTHREAD_WORK_ROOT:-${work_root}/gthread}"
pthread_prefix="${OPENMW_PS3_OSG_PTHREAD_PREFIX:-${gthread_work_root}/pthread-prefix}"
gthread_library="${OPENMW_PS3_OSG_GTHREAD_LIBRARY:-${gthread_work_root}/supplement/libopenmw_ps3_gthread.a}"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/ppu/bin:${PS3DEV}/bin:${PATH}"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

if [[ "${work_root}" == *' '* ]]; then
    printf 'WP-420 work root must not contain spaces: %s\n' "${work_root}" >&2
    exit 2
fi

mkdir -p "${root}/vendor-cache" "${work_root}" \
    "${header_root}/GL" "${header_root}/KHR"
if [[ ! -f "${osg_archive}" ]]; then
    curl --fail --location --output "${osg_archive}" "${osg_url}"
fi
[[ "$(stat --format='%s' "${osg_archive}")" == "${osg_bytes}" ]] || {
    printf 'Unexpected OpenSceneGraph archive size: %s\n' "${osg_archive}" >&2
    exit 1
}
printf '%s  %s\n' "${osg_sha256}" "${osg_archive}" \
    | sha256sum --check --status
printf '%s  %s\n' "${osg_sha512}" "${osg_archive}" \
    | sha512sum --check --status

glcore="${header_root}/GL/glcorearb.h"
khrplatform="${header_root}/KHR/khrplatform.h"
[[ -f "${glcore}" ]] \
    || curl --fail --location --output "${glcore}" "${glcore_url}"
[[ -f "${khrplatform}" ]] \
    || curl --fail --location --output "${khrplatform}" "${khrplatform_url}"
[[ "$(stat --format='%s' "${glcore}")" == "${glcore_bytes}" ]] \
    || { printf 'Unexpected glcorearb.h size\n' >&2; exit 1; }
[[ "$(stat --format='%s' "${khrplatform}")" == "${khrplatform_bytes}" ]] \
    || { printf 'Unexpected khrplatform.h size\n' >&2; exit 1; }
printf '%s  %s\n' "${glcore_sha256}" "${glcore}" \
    | sha256sum --check --status
printf '%s  %s\n' "${khrplatform_sha256}" "${khrplatform}" \
    | sha256sum --check --status

if [[ ! -f "${pthread_prefix}/lib/libpthread.a" \
    || ! -f "${gthread_library}" ]]; then
    OPENMW_PS3_GTHREAD_WORK_ROOT="${gthread_work_root}" \
    OPENMW_PS3_GTHREAD_PTHREAD_PREFIX="${pthread_prefix}" \
    OPENMW_PS3_GTHREAD_SUPPLEMENT_BUILD="$(dirname "${gthread_library}")" \
    OPENMW_PS3_GTHREAD_HOST_BUILD="${gthread_work_root}/contract-host" \
    OPENMW_PS3_GTHREAD_PPU_BUILD="${gthread_work_root}/contract-ppu" \
        bash "${root}/scripts/test-gthread-wp395.sh"
fi
for required in \
    "${pthread_prefix}/include/pthread.h" \
    "${pthread_prefix}/lib/libpthread.a" \
    "${gthread_library}"; do
    [[ -s "${required}" ]] || {
        printf 'Missing WP-395 thread prerequisite: %s\n' "${required}" >&2
        exit 1
    }
done

if [[ ! -f "${source_dir}/CMakeLists.txt" ]]; then
    mkdir -p "${source_root}"
    cmake -E chdir "${source_root}" cmake -E tar xf "${osg_archive}"
fi
if git -C "${source_dir}" apply --check "${overlay}" 2>/dev/null; then
    git -C "${source_dir}" apply "${overlay}"
elif git -C "${source_dir}" apply --reverse --check "${overlay}" 2>/dev/null; then
    :
else
    printf 'WP-420 OSG overlay is neither cleanly applicable nor already applied\n' >&2
    exit 1
fi
[[ "$(stat --format='%s' "${source_dir}/LICENSE.txt")" == "29956" ]]
printf '%s  %s\n' \
    "71a26c322ba253aea9c6d6982291ea86ddf3bf317bfe3eca0fdf49a9ebc8eb56" \
    "${source_dir}/LICENSE.txt" | sha256sum --check --status
grep -Fq 'OpenSceneGraph Public License, Version 1.0' \
    "${source_dir}/LICENSE.txt"

repo_alias="${work_root}/repo"
if [[ -L "${repo_alias}" ]]; then
    [[ "$(realpath "${repo_alias}")" == "${root}" ]] || {
        printf 'WP-420 repository alias points elsewhere: %s\n' "${repo_alias}" >&2
        exit 2
    }
elif [[ -e "${repo_alias}" ]]; then
    printf 'Refusing non-symlink repository alias: %s\n' "${repo_alias}" >&2
    exit 2
else
    ln -s "${root}" "${repo_alias}"
fi

ar rcs "${host_marker}"
"${PS3DEV}/ppu/bin/ppu-ar" rcs "${ppu_marker}"

common_osg_cmake=(
    -G Ninja
    -DCMAKE_BUILD_TYPE=Release
    -DDYNAMIC_OPENSCENEGRAPH=OFF
    -DDYNAMIC_OPENTHREADS=OFF
    -DBUILD_OSG_APPLICATIONS=OFF
    -DBUILD_OSG_EXAMPLES=OFF
    -DBUILD_DOCUMENTATION=OFF
    -DBUILD_OSG_PLUGINS=OFF
    -DBUILD_OSG_PLUGINS_BY_DEFAULT=OFF
    -DBUILD_OSG_DEPRECATED_SERIALIZERS=OFF
    -DBUILD_OSG_PACKAGES=OFF
    -DOSG_WINDOWING_SYSTEM=None
    -DOPENGL_PROFILE=GLCORE
    -DOPENGL_INCLUDE_DIR="${header_root}"
)

cmake -S "${source_dir}" -B "${host_build}" \
    "${common_osg_cmake[@]}" \
    -DOPENGL_gl_LIBRARY="${host_marker}" \
    '-DCMAKE_C_FLAGS=-O2 -ffunction-sections -fdata-sections' \
    '-DCMAKE_CXX_FLAGS=-O2 -ffunction-sections -fdata-sections -std=gnu++20' \
    '-DCMAKE_EXE_LINKER_FLAGS=-Wl,--gc-sections'
cmake --build "${host_build}" --target OpenThreads osg osgUtil \
    --parallel "${jobs}"

target_cxx_flags="-O2 -mcpu=cell -mhard-float -ffunction-sections -fdata-sections -mminimal-toc -std=gnu++20 -D__PSL1GHT__=1 -DINCLUDE_NP=1 -I${repo_alias}/platform/ps3/compat/include -I${header_root} -isystem ${pthread_prefix}/include -isystem ${PSL1GHT}/ppu/include"
cmake -S "${source_dir}" -B "${ppu_build}" \
    "${common_osg_cmake[@]}" \
    -DCMAKE_TOOLCHAIN_FILE="${repo_alias}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENGL_gl_LIBRARY="${ppu_marker}" \
    '-DCMAKE_C_FLAGS=-O2 -mcpu=cell -mhard-float -ffunction-sections -fdata-sections -D__PSL1GHT__=1 -DINCLUDE_NP=1' \
    -DCMAKE_CXX_FLAGS="${target_cxx_flags}" \
    '-DCMAKE_EXE_LINKER_FLAGS=-Wl,--gc-sections'
cmake --build "${ppu_build}" --target OpenThreads osg osgUtil \
    --parallel "${jobs}"

for build in "${host_build}" "${ppu_build}"; do
    grep -Fq 'DYNAMIC_OPENSCENEGRAPH:BOOL=OFF' "${build}/CMakeCache.txt"
    grep -Fq 'DYNAMIC_OPENTHREADS:BOOL=OFF' "${build}/CMakeCache.txt"
    grep -Fq 'OPENGL_PROFILE:STRING=GLCORE' "${build}/CMakeCache.txt"
    grep -Fq "OPENGL_INCLUDE_DIR:PATH=${header_root}" \
        "${build}/CMakeCache.txt"
    grep -Fq 'OSG_WINDOWING_SYSTEM:STRING=None' "${build}/CMakeCache.txt"
done
grep -Fq -- '-mminimal-toc' "${ppu_build}/CMakeCache.txt"

host_openthreads="${host_build}/lib/libOpenThreads.a"
host_osg="${host_build}/lib/libosg.a"
host_osgutil="${host_build}/lib/libosgUtil.a"
ppu_openthreads="${ppu_build}/lib/libOpenThreads.a"
ppu_osg="${ppu_build}/lib/libosg.a"
ppu_osgutil="${ppu_build}/lib/libosgUtil.a"
for archive_path in \
    "${host_openthreads}" "${host_osg}" "${host_osgutil}" \
    "${ppu_openthreads}" "${ppu_osg}" "${ppu_osgutil}"; do
    [[ -s "${archive_path}" ]] || {
        printf 'Missing OSG static archive: %s\n' "${archive_path}" >&2
        exit 1
    }
done

cmake -S "${repo_alias}" -B "${host_contract_build}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_OSG_PROBE=ON \
    -DOPENMW_PS3_OSG_STARTUP_LEVEL=4 \
    -DOPENMW_PS3_OSG_INCLUDE_DIR="${source_dir}/include" \
    -DOPENMW_PS3_OSG_GENERATED_INCLUDE_DIR="${host_build}/include" \
    -DOPENMW_PS3_OSG_GL_INCLUDE_DIR="${header_root}" \
    -DOPENMW_PS3_OSG_UTIL_LIBRARY="${host_osgutil}" \
    -DOPENMW_PS3_OSG_LIBRARY="${host_osg}" \
    -DOPENMW_PS3_OPENTHREADS_LIBRARY="${host_openthreads}"
cmake --build "${host_contract_build}" --target openmw_ps3_osg_probe \
    --parallel "${jobs}"
ctest --test-dir "${host_contract_build}" --output-on-failure \
    -R '^osg_contract$'

cmake -S "${repo_alias}" -B "${ppu_contract_build}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${repo_alias}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_OSG_PROBE=ON \
    -DOPENMW_PS3_OSG_STARTUP_LEVEL=4 \
    -DOPENMW_PS3_OSG_INCLUDE_DIR="${source_dir}/include" \
    -DOPENMW_PS3_OSG_GENERATED_INCLUDE_DIR="${ppu_build}/include" \
    -DOPENMW_PS3_OSG_GL_INCLUDE_DIR="${header_root}" \
    -DOPENMW_PS3_OSG_UTIL_LIBRARY="${ppu_osgutil}" \
    -DOPENMW_PS3_OSG_LIBRARY="${ppu_osg}" \
    -DOPENMW_PS3_OPENTHREADS_LIBRARY="${ppu_openthreads}" \
    -DOPENMW_PS3_GTHREAD_INCLUDE_DIR="${repo_alias}/platform/ps3/toolchain" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY="${gthread_library}" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a"
cmake --build "${ppu_contract_build}" --target openmw_ps3_osg_probe \
    --parallel "${jobs}"

host_probe="${host_contract_build}/platform/ps3/deps/openmw_ps3_osg_probe"
ppu_probe="${ppu_contract_build}/platform/ps3/deps/openmw_ps3_osg_probe.elf"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" \
    | tee "${host_contract_build}/openmw_ps3_osg_probe.txt"
grep -Fq 'osg_result passed=1 version=1 scene=1 bounds=1 culling=1 order=1' \
    <<< "${host_result}"
grep -Fq 'frontend_only=1 thread_start=1 condition=1 barrier=1 atomic=1' \
    <<< "${host_result}"
grep -Fq 'started=3 joined=3 unique_ids=3' <<< "${host_result}"
grep -Fq 'gl_calls=0 api_errors=0' <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"

size_file="${ppu_contract_build}/openmw_ps3_osg_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" | tee "${size_file}"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${size_file}")"
ppu_total="$(awk 'NR == 2 { print $4 }' "${size_file}")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 524288 ]] || {
    printf 'WP-420 PPU BSS exceeds 512 KiB: %s\n' "${ppu_bss}" >&2
    exit 1
}
[[ "${ppu_total}" =~ ^[0-9]+$ && "${ppu_total}" -lt 4194304 ]] || {
    printf 'WP-420 linked PPU contract exceeds 4 MiB: %s\n' "${ppu_total}" >&2
    exit 1
}

OPENMW_PS3_OSG_BUILD_DIR="${ppu_contract_build}" \
    bash "${root}/scripts/package-osg-probe.sh"

sha256sum \
    "${osg_archive}" "${glcore}" "${khrplatform}" "${overlay}" \
    "${host_openthreads}" "${host_osg}" "${host_osgutil}" \
    "${ppu_openthreads}" "${ppu_osg}" "${ppu_osgutil}" \
    "${host_probe}" "${ppu_probe}" \
    | tee "${work_root}/wp420-sha256.txt"

printf '%s\n' \
    'WP-420 OSG/OpenThreads contract passed:' \
    "  source: OpenSceneGraph 3.6.5 commit ${osg_commit}" \
    '  profile: static core osg + osgUtil + OpenThreads; native RSX front end' \
    "  host semantic hash: ${expected_semantic_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  PPU total: ${ppu_total} bytes" \
    "  RPCS3-ready stage: ${root}/build/wp420-contract-rpcs3"
