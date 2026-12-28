#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
cache_home="${XDG_CACHE_HOME:-${HOME}/.cache}"
work_root="${OPENMW_PS3_MYGUI_WORK_ROOT:-${cache_home}/openmw-ps3/wp440-mygui}"
download_dir="${work_root}/downloads"
archive="${download_dir}/MyGUI3.4.3.zip"
source_root="${work_root}/source"
source_dir="${source_root}/mygui-MyGUI3.4.3"
host_build="${work_root}/build-host"
ppu_build="${work_root}/build-ppu"
host_prefix="${work_root}/prefix-host"
ppu_prefix="${work_root}/prefix-ppu"
host_contract="${work_root}/contract-host"
sanitize_contract="${work_root}/contract-host-sanitize"
ppu_contract="${work_root}/contract-ppu"
compat_object="${work_root}/generated/globals_io_ps3.o"
expected_archive_sha="5dd90e8d2c069377f1690db075c9838086e540572e4d8ebdcddb6d76a25309c3"
expected_archive_bytes="19797926"
expected_license_sha="b1f990c5e6b217bd96b8b83be4627201cd0c566cb691b65140f8bdcb6c4397ee"
expected_semantic_hash="56b0ab04be70abf5"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export OPENMW_PS3_REPO_ROOT="${root}"

if [[ "${root}" == *' '* || "${work_root}" == *' '* ]]; then
    printf 'WP-440 repository and work roots must not contain spaces:\n  %s\n  %s\n' \
        "${root}" "${work_root}" >&2
    exit 2
fi
mkdir -p "${download_dir}" "${source_root}"

if [[ ! -s "${archive}" ]]; then
    curl --fail --location --retry 3 \
        'https://github.com/MyGUI/mygui/archive/refs/tags/MyGUI3.4.3.zip' \
        --output "${archive}"
fi
[[ "$(stat -c '%s' "${archive}")" == "${expected_archive_bytes}" ]]
printf '%s  %s\n' "${expected_archive_sha}" "${archive}" | \
    sha256sum --check --status

if [[ ! -d "${source_dir}" ]]; then
    (cd "${source_root}" && cmake -E tar xvf "${archive}" >/dev/null)
fi
[[ -f "${source_dir}/COPYING.MIT" ]]
printf '%s  %s\n' "${expected_license_sha}" \
    "${source_dir}/COPYING.MIT" | sha256sum --check --status
grep -Fq '#define MYGUI_VERSION_MAJOR 3' \
    "${source_dir}/MyGUIEngine/include/MyGUI_Prerequest.h"
grep -Fq '#define MYGUI_VERSION_MINOR 4' \
    "${source_dir}/MyGUIEngine/include/MyGUI_Prerequest.h"
grep -Fq '#define MYGUI_VERSION_PATCH 3' \
    "${source_dir}/MyGUIEngine/include/MyGUI_Prerequest.h"

mygui_options=(
    -G Ninja
    -DCMAKE_BUILD_TYPE=Release
    -DMYGUI_STATIC=ON
    -DMYGUI_RENDERSYSTEM=1
    -DMYGUI_USE_FREETYPE=ON
    -DMYGUI_DISABLE_PLUGINS=ON
    -DMYGUI_DONT_USE_OBSOLETE=ON
    -DMYGUI_MSDF_FONTS=OFF
    -DMYGUI_BUILD_DEMOS=OFF
    -DMYGUI_BUILD_TEST_APP=OFF
    -DMYGUI_BUILD_TOOLS=OFF
    -DMYGUI_BUILD_UNITTESTS=OFF
    -DMYGUI_BUILD_WRAPPER=OFF
    -DMYGUI_CREATE_PACKAGE=OFF
    -DMYGUI_INSTALL_DOCS=OFF
)

cmake -S "${source_dir}" -B "${host_build}" \
    "${mygui_options[@]}" \
    -DCMAKE_INSTALL_PREFIX="${host_prefix}"
cmake --build "${host_build}" --parallel "${jobs}"
cmake --install "${host_build}"

cmake -S "${source_dir}" -B "${ppu_build}" \
    "${mygui_options[@]}" \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    '-DCMAKE_C_FLAGS_RELEASE=-O3 -DNDEBUG -mminimal-toc' \
    '-DCMAKE_CXX_FLAGS_RELEASE=-O3 -DNDEBUG -mminimal-toc' \
    -DCMAKE_INSTALL_PREFIX="${ppu_prefix}"
cmake --build "${ppu_build}" --parallel "${jobs}"
cmake --install "${ppu_build}"

for prefix in "${host_prefix}" "${ppu_prefix}"; do
    [[ -s "${prefix}/include/MYGUI/MyGUI.h" ]]
    [[ -s "${prefix}/lib/libMyGUIEngineStatic.a" ]]
done
"${PS3DEV}/ppu/bin/ppu-nm" -C --defined-only \
    "${ppu_prefix}/lib/libMyGUIEngineStatic.a" | \
    grep -F 'MyGUI::ResourceTrueTypeFont::initialise()' >/dev/null

common_host_args=(
    -DBUILD_TESTING=ON
    -DCMAKE_BUILD_TYPE=Release
    -DOPENMW_PS3_BUILD_MYGUI_PROBE=ON
    -DOPENMW_PS3_MYGUI_STARTUP_LEVEL=6
    "-DOPENMW_PS3_MYGUI_INCLUDE_DIR=${host_prefix}/include/MYGUI"
    "-DOPENMW_PS3_MYGUI_LIBRARY=${host_prefix}/lib/libMyGUIEngineStatic.a"
)
cmake -S "${root}" -B "${host_contract}" -G Ninja \
    "${common_host_args[@]}"
cmake --build "${host_contract}" --parallel "${jobs}"
ctest --test-dir "${host_contract}" --output-on-failure
host_probe="${host_contract}/platform/ps3/deps/openmw_ps3_mygui_probe"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" | tee \
    "${host_contract}/openmw_ps3_mygui_probe.txt"
grep -Fq 'mygui_result passed=1 version=197635 static=1 plugins_disabled=1 unicode=1 xml=1 values=1 memory_stream=1 font_object=1 freetype=1 xml_bytes=85' \
    <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"
grep -Fq 'OPENMW_PS3_WP440_MYGUI_END failures=0' <<< "${host_result}"

cmake -S "${root}" -B "${sanitize_contract}" -G Ninja \
    "${common_host_args[@]}" \
    '-DCMAKE_C_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_CXX_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_EXE_LINKER_FLAGS=-fsanitize=address,undefined'
cmake --build "${sanitize_contract}" --parallel "${jobs}"
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1 \
    ctest --test-dir "${sanitize_contract}" --output-on-failure

pthread_prefix="${OPENMW_PS3_MYGUI_PTHREAD_PREFIX:-${cache_home}/openmw-ps3/wp395-final/pthread-prefix}"
gthread_library="${OPENMW_PS3_MYGUI_GTHREAD_LIBRARY:-${cache_home}/openmw-ps3/wp395-final/supplement/libopenmw_ps3_gthread.a}"
[[ -s "${pthread_prefix}/lib/libpthread.a" ]]
[[ -s "${gthread_library}" ]]
PS3DEV="${PS3DEV}" bash \
    "${root}/scripts/make-ps3-libstdcxx-globals-object.sh" \
    "${compat_object}"

cmake -S "${root}" -B "${ppu_contract}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_MYGUI_PROBE=ON \
    -DOPENMW_PS3_MYGUI_STARTUP_LEVEL=6 \
    -DOPENMW_PS3_MYGUI_INCLUDE_DIR="${ppu_prefix}/include/MYGUI" \
    -DOPENMW_PS3_MYGUI_LIBRARY="${ppu_prefix}/lib/libMyGUIEngineStatic.a" \
    -DOPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT="${compat_object}" \
    -DOPENMW_PS3_GTHREAD_INCLUDE_DIR="${root}/platform/ps3/toolchain" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY="${gthread_library}" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a"
cmake --build "${ppu_contract}" --target openmw_ps3_mygui_probe \
    --parallel "${jobs}"

ppu_probe="${ppu_contract}/platform/ps3/deps/openmw_ps3_mygui_probe.elf"
size_file="${ppu_contract}/openmw_ps3_mygui_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" | tee "${size_file}"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${size_file}")"
ppu_total="$(awk 'NR == 2 { print $4 }' "${size_file}")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 524288 ]]
[[ "${ppu_total}" =~ ^[0-9]+$ && "${ppu_total}" -lt 3145728 ]]

nm_output="$("${PS3DEV}/ppu/bin/ppu-nm" -n -C "${ppu_probe}")"
ctor_dump="$("${PS3DEV}/ppu/bin/ppu-readelf" -x .ctors "${ppu_probe}" | tr -d '[:space:]')"
symbol_address() {
    local symbol="$1"
    local address
    address="$(awk -v symbol="${symbol}" '$3 == symbol { print $1; exit }' \
        <<< "${nm_output}")"
    [[ -n "${address}" ]]
    printf '%s' "${address: -8}"
}
ios_address="$(symbol_address '_GLOBAL__sub_I.00090__ZSt3cin')"
ios_prefix="${ctor_dump%%${ios_address}*}"
[[ "${ios_prefix}" != "${ctor_dump}" ]]
for runtime_symbol in sbrk_init __syscalls_init __glob_file_init init_metalock; do
    runtime_address="$(symbol_address "${runtime_symbol}")"
    runtime_prefix="${ctor_dump%%${runtime_address}*}"
    [[ "${runtime_prefix}" != "${ctor_dump}" ]]
    [[ "${#ios_prefix}" -lt "${#runtime_prefix}" ]]
done

OPENMW_PS3_MYGUI_BUILD_DIR="${ppu_contract}" \
OPENMW_PS3_MYGUI_STAGE_DIR="${root}/build/wp440-mygui-rpcs3" \
    bash "${root}/scripts/package-mygui-probe.sh"

sha256sum \
    "${archive}" \
    "${source_dir}/COPYING.MIT" \
    "${compat_object}" \
    "${host_prefix}/lib/libMyGUIEngineStatic.a" \
    "${ppu_prefix}/lib/libMyGUIEngineStatic.a" \
    "${host_probe}" \
    "${ppu_probe}" | tee "${work_root}/wp440-sha256.txt"

printf '%s\n' \
    'WP-440 MyGUI runtime contract passed:' \
    '  version: 3.4.3' \
    '  render backend: Dummy (OpenMW supplies the OSG platform layer)' \
    '  compiled features: static core, XML, Unicode, FreeType' \
    '  plugins/demos/tools/tests/wrappers: excluded' \
    "  semantic hash: ${expected_semantic_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  PPU total: ${ppu_total} bytes" \
    "  Cell prefix: ${ppu_prefix}" \
    "  RPCS3-ready stage: ${root}/build/wp440-mygui-rpcs3"
