#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
cache_home="${XDG_CACHE_HOME:-${HOME}/.cache}"
work_root="${OPENMW_PS3_LUA_WORK_ROOT:-${cache_home}/openmw-ps3/wp450-lua-5.4.8}"
download_dir="${work_root}/downloads"
archive="${download_dir}/lua-5.4.8.tar.gz"
host_source="${work_root}/source-host/lua-5.4.8"
ppu_source="${work_root}/source-ppu/lua-5.4.8"
host_prefix="${work_root}/prefix-host"
ppu_prefix="${work_root}/prefix-ppu"
host_contract="${work_root}/contract-host"
sanitize_contract="${work_root}/contract-host-sanitize"
diagnostic_root="${work_root}/contract-host-diagnostic"
ppu_contract="${work_root}/contract-ppu"
expected_archive_sha="4f18ddae154e793e46eeab727c59ef1c0c0c2b744e7b94219710d76f530629ae"
expected_archive_bytes="374332"
expected_license_sha="3773a4900f3539c56aea9d6cd48d71c8751d495c4abc28472706bb9553d1493c"
expected_semantic_hash="6402ff7415297f97"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export OPENMW_PS3_REPO_ROOT="${root}"

if [[ "${root}" == *' '* || "${work_root}" == *' '* ]]; then
    printf 'WP-450 repository and work roots must not contain spaces:\n  %s\n  %s\n' \
        "${root}" "${work_root}" >&2
    exit 2
fi
mkdir -p "${download_dir}" "${work_root}/source-host" \
    "${work_root}/source-ppu"

if [[ ! -s "${archive}" ]]; then
    curl --fail --location --retry 3 \
        'https://www.lua.org/ftp/lua-5.4.8.tar.gz' \
        --output "${archive}"
fi
[[ "$(stat -c '%s' "${archive}")" == "${expected_archive_bytes}" ]]
printf '%s  %s\n' "${expected_archive_sha}" "${archive}" | \
    sha256sum --check --status

if [[ ! -d "${host_source}" ]]; then
    tar -xzf "${archive}" -C "${work_root}/source-host"
fi
if [[ ! -d "${ppu_source}" ]]; then
    tar -xzf "${archive}" -C "${work_root}/source-ppu"
fi
for source in "${host_source}" "${ppu_source}"; do
    [[ -f "${source}/doc/readme.html" ]]
    printf '%s  %s\n' "${expected_license_sha}" \
        "${source}/doc/readme.html" | sha256sum --check --status
    grep -Fq '#define LUA_VERSION_MAJOR' "${source}/src/lua.h"
    grep -Fq '#define LUA_VERSION_RELEASE' "${source}/src/lua.h"
    grep -Fq '#define LUA_VERSION_RELEASE_NUM' "${source}/src/lua.h"
done
grep -Eq '#define LUA_VERSION_MAJOR[[:space:]]+"5"' \
    "${host_source}/src/lua.h"
grep -Eq '#define LUA_VERSION_MINOR[[:space:]]+"4"' \
    "${host_source}/src/lua.h"
grep -Eq '#define LUA_VERSION_RELEASE[[:space:]]+"8"' \
    "${host_source}/src/lua.h"

common_cflags=(
    -O2
    -g0
    -Wall
    -Wextra
    -DLUA_COMPAT_5_3
    -ffunction-sections
    -fdata-sections
)
make -C "${host_source}/src" liblua.a \
    'CC=cc -std=gnu99' 'AR=ar rcs' RANLIB=ranlib \
    "CFLAGS=${common_cflags[*]}"

ppu_cflags=(
    "${common_cflags[@]}"
    -mcpu=cell
    -mhard-float
    -fmodulo-sched
    -mminimal-toc
    -DINCLUDE_NP=1
)
make -C "${ppu_source}/src" liblua.a \
    "CC=${PS3DEV}/ppu/bin/ppu-gcc -std=gnu99" \
    "AR=${PS3DEV}/ppu/bin/ppu-ar rcs" \
    "RANLIB=${PS3DEV}/ppu/bin/ppu-ranlib" \
    "CFLAGS=${ppu_cflags[*]}"

headers=(lua.h luaconf.h lualib.h lauxlib.h lua.hpp)
for prefix in "${host_prefix}" "${ppu_prefix}"; do
    cmake -E make_directory "${prefix}/include" "${prefix}/lib"
done
for header in "${headers[@]}"; do
    cmake -E copy "${host_source}/src/${header}" "${host_prefix}/include/${header}"
    cmake -E copy "${ppu_source}/src/${header}" "${ppu_prefix}/include/${header}"
done
cmake -E copy "${host_source}/src/liblua.a" "${host_prefix}/lib/liblua.a"
cmake -E copy "${ppu_source}/src/liblua.a" "${ppu_prefix}/lib/liblua.a"

for prefix in "${host_prefix}" "${ppu_prefix}"; do
    [[ -s "${prefix}/include/lua.h" ]]
    [[ -s "${prefix}/include/lauxlib.h" ]]
    [[ -s "${prefix}/lib/liblua.a" ]]
done
ppu_nm_output="$("${PS3DEV}/ppu/bin/ppu-nm" -g --defined-only \
    "${ppu_prefix}/lib/liblua.a")"
for symbol in lua_newstate lua_pcallk lua_dump luaopen_coroutine luaopen_os; do
    grep -Eq " [TDB] ${symbol}$" <<< "${ppu_nm_output}"
done

common_host_args=(
    -DBUILD_TESTING=ON
    -DCMAKE_BUILD_TYPE=Release
    -DOPENMW_PS3_BUILD_LUA_PROBE=ON
    -DOPENMW_PS3_LUA_STARTUP_LEVEL=6
    "-DOPENMW_PS3_LUA_INCLUDE_DIR=${host_prefix}/include"
    "-DOPENMW_PS3_LUA_LIBRARY=${host_prefix}/lib/liblua.a"
)
cmake -S "${root}" -B "${host_contract}" -G Ninja \
    "${common_host_args[@]}"
cmake --build "${host_contract}" --parallel "${jobs}"
ctest --test-dir "${host_contract}" --output-on-failure
host_probe="${host_contract}/platform/ps3/deps/openmw_ps3_lua_probe"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" | tee \
    "${host_contract}/openmw_ps3_lua_probe.txt"
grep -Fq 'lua_result passed=1 static=1 version_ok=1 abi=1 allocator=1 libraries=1 language=1 coroutine=1 bytecode=1 errors=1 released=1 version=504 integer_bits=64 number_bits=64 bytecode_bytes=234 peak_bytes=21489' \
    <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"
grep -Fq 'OPENMW_PS3_WP450_LUA_END failures=0' <<< "${host_result}"

cmake -S "${root}" -B "${sanitize_contract}" -G Ninja \
    "${common_host_args[@]}" \
    '-DCMAKE_C_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_CXX_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_EXE_LINKER_FLAGS=-fsanitize=address,undefined'
cmake --build "${sanitize_contract}" --parallel "${jobs}"
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1 \
    ctest --test-dir "${sanitize_contract}" --output-on-failure

for level in 0 1 2 3 4 5; do
    diagnostic_build="${diagnostic_root}-${level}"
    cmake -S "${root}" -B "${diagnostic_build}" -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DOPENMW_PS3_BUILD_LUA_PROBE=ON \
        -DOPENMW_PS3_LUA_STARTUP_LEVEL="${level}" \
        -DOPENMW_PS3_LUA_INCLUDE_DIR="${host_prefix}/include" \
        -DOPENMW_PS3_LUA_LIBRARY="${host_prefix}/lib/liblua.a"
    cmake --build "${diagnostic_build}" --target openmw_ps3_lua_probe \
        --parallel "${jobs}"
    diagnostic_probe="${diagnostic_build}/platform/ps3/deps/openmw_ps3_lua_probe"
    set +e
    diagnostic_result="$("${diagnostic_probe}" 2>&1)"
    diagnostic_status=$?
    set -e
    [[ "${diagnostic_status}" -ne 0 ]]
    grep -Fq 'lua_result passed=0' <<< "${diagnostic_result}"
    grep -Fq 'OPENMW_PS3_WP450_LUA_END failures=1' <<< "${diagnostic_result}"
done

cmake -S "${root}" -B "${ppu_contract}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_LUA_PROBE=ON \
    -DOPENMW_PS3_LUA_STARTUP_LEVEL=6 \
    -DOPENMW_PS3_LUA_INCLUDE_DIR="${ppu_prefix}/include" \
    -DOPENMW_PS3_LUA_LIBRARY="${ppu_prefix}/lib/liblua.a"
cmake --build "${ppu_contract}" --target openmw_ps3_lua_probe \
    --parallel "${jobs}"

ppu_probe="${ppu_contract}/platform/ps3/deps/openmw_ps3_lua_probe.elf"
size_file="${ppu_contract}/openmw_ps3_lua_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" | tee "${size_file}"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${size_file}")"
ppu_total="$(awk 'NR == 2 { print $4 }' "${size_file}")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 524288 ]]
[[ "${ppu_total}" =~ ^[0-9]+$ && "${ppu_total}" -lt 1572864 ]]

OPENMW_PS3_LUA_BUILD_DIR="${ppu_contract}" \
OPENMW_PS3_LUA_STAGE_DIR="${root}/build/wp450-lua-rpcs3" \
    bash "${root}/scripts/package-lua-probe.sh"

sha256sum \
    "${archive}" \
    "${host_source}/doc/readme.html" \
    "${root}/overlays/lua-5.4.8/lua-ps3-cxx-limits.hpp" \
    "${host_prefix}/lib/liblua.a" \
    "${ppu_prefix}/lib/liblua.a" \
    "${host_probe}" \
    "${ppu_probe}" | tee "${work_root}/wp450-sha256.txt"

printf '%s\n' \
    'WP-450 standard Lua runtime contract passed:' \
    '  version: 5.4.8' \
    '  build: generic embedded static library; LuaJIT and dynamic modules excluded' \
    '  ABI: 64-bit integer and 64-bit number' \
    '  OpenMW libraries: base, coroutine, math, string, table, os, debug' \
    "  semantic hash: ${expected_semantic_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  PPU total: ${ppu_total} bytes" \
    "  Cell prefix: ${ppu_prefix}" \
    "  RPCS3-ready stage: ${root}/build/wp450-lua-rpcs3"
