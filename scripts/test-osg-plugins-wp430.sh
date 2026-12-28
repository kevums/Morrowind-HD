#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
work_root="${OPENMW_PS3_OSG_PLUGINS_WORK_ROOT:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp430-osg-plugins}"
osg_work="${work_root}/osg"
source_dir="${osg_work}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db"
host_build="${osg_work}/build-host"
ppu_build="${osg_work}/build-ppu"
header_root="${osg_work}/khronos-headers"
prefix="${work_root}/prefix-ppu"
host_contract="${work_root}/contract-host"
sanitize_contract="${work_root}/contract-host-sanitize"
ppu_contract="${work_root}/contract-ppu"
expected_hash="ff072dbe3b808c99"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/ppu/bin:${PS3DEV}/bin:${PATH}"

if [[ "${work_root}" == *' '* ]]; then
    printf 'WP-430 work root must not contain spaces: %s\n' "${work_root}" >&2
    exit 2
fi
mkdir -p "${work_root}"

pthread_prefix="${OPENMW_PS3_OSG_PTHREAD_PREFIX:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp395-final/pthread-prefix}"
gthread_library="${OPENMW_PS3_OSG_GTHREAD_LIBRARY:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp395-final/supplement/libopenmw_ps3_gthread.a}"

# Establish the exact OSG 3.6.5 source, accepted overlays, complete nodekit
# surface, and host/Cell baseline before enabling any plugin.
OPENMW_PS3_OSG_COMPONENTS_WORK_ROOT="${work_root}" \
OPENMW_PS3_OSG_PTHREAD_PREFIX="${pthread_prefix}" \
OPENMW_PS3_OSG_GTHREAD_LIBRARY="${gthread_library}" \
    bash "${root}/scripts/test-osg-components-wp425.sh"

plugin_flags=(
    -DBUILD_OSG_PLUGIN_BMP=ON
    -DBUILD_OSG_PLUGIN_DDS=ON
    -DBUILD_OSG_PLUGIN_FREETYPE=ON
    -DBUILD_OSG_PLUGIN_JPEG=ON
    -DBUILD_OSG_PLUGIN_OSG=ON
    -DBUILD_OSG_PLUGIN_PNG=ON
    -DBUILD_OSG_PLUGIN_TGA=ON
)
cmake -S "${source_dir}" -B "${host_build}" "${plugin_flags[@]}"
cmake -S "${source_dir}" -B "${ppu_build}" "${plugin_flags[@]}"

plugins=(bmp dds freetype jpeg osg png serializers_osg tga)
plugin_targets=()
for plugin in "${plugins[@]}"; do
    plugin_targets+=("osgdb_${plugin}")
done
cmake --build "${host_build}" --target "${plugin_targets[@]}" --parallel "${jobs}"
cmake --build "${ppu_build}" --target "${plugin_targets[@]}" --parallel "${jobs}"

components=(OpenThreads osg osgUtil osgAnimation osgDB osgGA osgFX osgParticle osgText osgShadow osgSim osgViewer)
mkdir -p "${prefix}/include" "${prefix}/lib"
cmake -E copy_directory "${source_dir}/include" "${prefix}/include"
cmake -E copy_directory "${ppu_build}/include" "${prefix}/include"
for library in "${components[@]}"; do
    cmake -E copy "${ppu_build}/lib/lib${library}.a" "${prefix}/lib"
done
for plugin in "${plugins[@]}"; do
    cmake -E copy "${ppu_build}/lib/libosgdb_${plugin}.a" "${prefix}/lib"
done

cache_value()
{
    local cache="$1"
    local variable="$2"
    sed -n "s|^${variable}:FILEPATH=||p" "${cache}" | head -n 1
}
host_freetype="$(cache_value "${host_build}/CMakeCache.txt" FREETYPE_LIBRARY_RELEASE)"
host_jpeg="$(cache_value "${host_build}/CMakeCache.txt" JPEG_LIBRARY_RELEASE)"
host_png="$(cache_value "${host_build}/CMakeCache.txt" PNG_LIBRARY_RELEASE)"
host_zlib="$(cache_value "${host_build}/CMakeCache.txt" ZLIB_LIBRARY_RELEASE)"
ppu_freetype="$(cache_value "${ppu_build}/CMakeCache.txt" FREETYPE_LIBRARY_RELEASE)"
ppu_jpeg="$(cache_value "${ppu_build}/CMakeCache.txt" JPEG_LIBRARY_RELEASE)"
ppu_png="$(cache_value "${ppu_build}/CMakeCache.txt" PNG_LIBRARY_RELEASE)"
ppu_zlib="$(cache_value "${ppu_build}/CMakeCache.txt" ZLIB_LIBRARY_RELEASE)"
for required in "${host_freetype}" "${host_jpeg}" "${host_png}" "${host_zlib}" \
    "${ppu_freetype}" "${ppu_jpeg}" "${ppu_png}" "${ppu_zlib}"; do
    [[ -s "${required}" ]]
done

host_args=()
ppu_args=()
for plugin in "${plugins[@]}"; do
    variable="${plugin^^}"
    host_args+=("-DOPENMW_PS3_OSGDB_${variable}_LIBRARY=${host_build}/lib/libosgdb_${plugin}.a")
    ppu_args+=("-DOPENMW_PS3_OSGDB_${variable}_LIBRARY=${ppu_build}/lib/libosgdb_${plugin}.a")
done
component_vars=(OSG_TEXT OSG_DB OSG_UTIL OSG OPENTHREADS)
component_libs=(osgText osgDB osgUtil osg OpenThreads)
for index in "${!component_vars[@]}"; do
    variable="${component_vars[index]}"
    library="${component_libs[index]}"
    host_args+=("-DOPENMW_PS3_${variable}_LIBRARY=${host_build}/lib/lib${library}.a")
    ppu_args+=("-DOPENMW_PS3_${variable}_LIBRARY=${ppu_build}/lib/lib${library}.a")
done

common_host_args=(
    -DBUILD_TESTING=ON
    -DCMAKE_BUILD_TYPE=Release
    -DOPENMW_PS3_BUILD_OSG_COMPONENTS_PROBE=OFF
    -DOPENMW_PS3_BUILD_OSG_PLUGINS_PROBE=ON
    "-DOPENMW_PS3_OSG_INCLUDE_DIR=${source_dir}/include"
    "-DOPENMW_PS3_OSG_GENERATED_INCLUDE_DIR=${host_build}/include"
    "-DOPENMW_PS3_OSG_GL_INCLUDE_DIR=${header_root}"
    "-DOPENMW_PS3_FREETYPE_LIBRARY=${host_freetype}"
    "-DOPENMW_PS3_JPEG_LIBRARY=${host_jpeg}"
    "-DOPENMW_PS3_PNG_LIBRARY=${host_png}"
    "-DOPENMW_PS3_ZLIB_LIBRARY=${host_zlib}"
)
cmake -S "${root}" -B "${host_contract}" -G Ninja \
    "${common_host_args[@]}" "${host_args[@]}"
cmake --build "${host_contract}" --parallel "${jobs}"
ctest --test-dir "${host_contract}" --output-on-failure

host_probe="${host_contract}/platform/ps3/deps/openmw_ps3_osg_plugins_probe"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" | tee "${host_contract}/openmw_ps3_osg_plugins_probe.txt"
grep -Fq 'osg_plugins passed=1 bmp=1 dds=1 freetype=1 jpeg=1 osg=1 png=1 serializers_osg=1 tga=1 registered=8 roundtrips=5' <<< "${host_result}"
grep -Fq 'gl_calls=0 api_errors=0' <<< "${host_result}"
grep -Fq "hash=${expected_hash}" <<< "${host_result}"

cmake -S "${root}" -B "${sanitize_contract}" -G Ninja \
    "${common_host_args[@]}" "${host_args[@]}" \
    '-DCMAKE_C_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_CXX_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_EXE_LINKER_FLAGS=-fsanitize=address,undefined'
cmake --build "${sanitize_contract}" --parallel "${jobs}"
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1 \
    ctest --test-dir "${sanitize_contract}" --output-on-failure

cmake -S "${root}" -B "${ppu_contract}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_OSG_COMPONENTS_PROBE=OFF \
    -DOPENMW_PS3_BUILD_OSG_PLUGINS_PROBE=ON \
    -DOPENMW_PS3_OSG_INCLUDE_DIR="${source_dir}/include" \
    -DOPENMW_PS3_OSG_GENERATED_INCLUDE_DIR="${ppu_build}/include" \
    -DOPENMW_PS3_OSG_GL_INCLUDE_DIR="${header_root}" \
    -DOPENMW_PS3_FREETYPE_LIBRARY="${ppu_freetype}" \
    -DOPENMW_PS3_JPEG_LIBRARY="${ppu_jpeg}" \
    -DOPENMW_PS3_PNG_LIBRARY="${ppu_png}" \
    -DOPENMW_PS3_ZLIB_LIBRARY="${ppu_zlib}" \
    -DOPENMW_PS3_GTHREAD_INCLUDE_DIR="${root}/platform/ps3/toolchain" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY="${gthread_library}" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a" \
    "${ppu_args[@]}"
cmake --build "${ppu_contract}" --target openmw_ps3_osg_plugins_probe \
    --parallel "${jobs}"

ppu_probe="${ppu_contract}/platform/ps3/deps/openmw_ps3_osg_plugins_probe.elf"
size_file="${ppu_contract}/openmw_ps3_osg_plugins_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" | tee "${size_file}"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${size_file}")"
ppu_total="$(awk 'NR == 2 { print $4 }' "${size_file}")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 524288 ]]
[[ "${ppu_total}" =~ ^[0-9]+$ && "${ppu_total}" -lt 10485760 ]]

OPENMW_PS3_OSG_PLUGINS_BUILD_DIR="${ppu_contract}" \
OPENMW_PS3_OSG_PLUGINS_STAGE_DIR="${root}/build/wp430-plugins-rpcs3" \
    bash "${root}/scripts/package-osg-plugins-probe.sh"

hash_inputs=("${host_probe}" "${ppu_probe}")
for build in "${host_build}" "${ppu_build}"; do
    for plugin in "${plugins[@]}"; do
        hash_inputs+=("${build}/lib/libosgdb_${plugin}.a")
    done
done
sha256sum "${hash_inputs[@]}" | tee "${work_root}/wp430-sha256.txt"

printf '%s\n' \
    'WP-430 static OSG plugin contract passed:' \
    '  retained plugins: bmp dds freetype jpeg osg png serializers_osg tga' \
    "  host semantic hash: ${expected_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  PPU total: ${ppu_total} bytes" \
    "  Cell prefix: ${prefix}" \
    "  RPCS3-ready stage: ${root}/build/wp430-plugins-rpcs3"
