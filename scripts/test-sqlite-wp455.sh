#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
cache_home="${XDG_CACHE_HOME:-${HOME}/.cache}"
work_root="${OPENMW_PS3_SQLITE_WORK_ROOT:-${cache_home}/openmw-ps3/wp455-sqlite-3.41.1}"
download_dir="${work_root}/downloads"
archive="${download_dir}/sqlite-amalgamation-3410100.zip"
host_source="${work_root}/source-host/sqlite-amalgamation-3410100"
ppu_source="${work_root}/source-ppu/sqlite-amalgamation-3410100"
host_build="${work_root}/build-host-repro"
ppu_build="${work_root}/build-ppu-repro"
sanitize_build="${work_root}/build-host-sanitize"
host_prefix="${work_root}/prefix-host"
ppu_prefix="${work_root}/prefix-ppu"
host_contract="${work_root}/contract-host-repro"
sanitize_contract="${work_root}/contract-host-sanitize"
diagnostic_root="${work_root}/contract-host-diagnostic"
ppu_contract="${work_root}/contract-ppu-repro"
pthread_prefix="${OPENMW_PS3_PTHREAD_PREFIX:-${cache_home}/openmw-ps3/wp395-final/pthread-prefix}"
lua_host_prefix="${OPENMW_PS3_LUA_HOST_PREFIX:-${cache_home}/openmw-ps3/wp450-lua-5.4.8/prefix-host}"
patch_file="${root}/overlays/sqlite-3.41.1/wp455-pthread-mutex-selection.patch"
expected_archive_sha="df0d54bf246521360c8148f64e7e5ad07a4665b4f902339e844f4c493d535ff5"
expected_archive_sha512="7de291709e88fffc693cf24ac675950cfc35c1bf7631cfea95167105720a05cf37fb943c57c5c985db2eeaa57b31894b3c0df98a7bd2939b5746fc5a24b5ae87"
expected_archive_bytes="2622725"
expected_header_sha="2b119eb6d2819d2b9e7d8fb36df27f56e0f2931e51681b31fcfed0ff18673a0c"
expected_semantic_hash="dc49b6d33fa9ce49"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export OPENMW_PS3_REPO_ROOT="${root}"

if [[ "${root}" == *' '* || "${work_root}" == *' '* ]]; then
    printf 'WP-455 repository and work roots must not contain spaces:\n  %s\n  %s\n' \
        "${root}" "${work_root}" >&2
    exit 2
fi
mkdir -p "${download_dir}" "${work_root}/source-host" \
    "${work_root}/source-ppu" "${host_build}" "${ppu_build}" \
    "${sanitize_build}"
[[ -s "${pthread_prefix}/include/pthread.h" ]]
[[ -s "${pthread_prefix}/lib/libpthread.a" ]]
[[ -s "${lua_host_prefix}/include/lua.h" ]]
[[ -s "${lua_host_prefix}/lib/liblua.a" ]]

if [[ ! -s "${archive}" ]]; then
    curl --fail --location --retry 3 \
        'https://www.sqlite.org/2023/sqlite-amalgamation-3410100.zip' \
        --output "${archive}"
fi
[[ "$(stat -c '%s' "${archive}")" == "${expected_archive_bytes}" ]]
printf '%s  %s\n' "${expected_archive_sha}" "${archive}" | \
    sha256sum --check --status
printf '%s  %s\n' "${expected_archive_sha512}" "${archive}" | \
    sha512sum --check --status

extract_archive() {
    local destination="$1"
    local source="$2"
    if [[ ! -d "${source}" ]]; then
        (cd "${destination}" && cmake -E tar xf "${archive}")
    fi
    [[ -s "${source}/sqlite3.c" && -s "${source}/sqlite3.h" ]]
}

apply_mutex_patch() {
    local source="$1"
    if patch --batch --forward --dry-run --silent -d "${source}" -p1 \
            < "${patch_file}" >/dev/null 2>&1; then
        patch --batch --forward --silent -d "${source}" -p1 \
            < "${patch_file}"
    elif patch --batch --reverse --dry-run --silent -d "${source}" -p1 \
            < "${patch_file}" >/dev/null 2>&1; then
        :
    else
        printf 'WP-455 SQLite mutex patch is neither cleanly applicable nor already applied: %s\n' \
            "${source}" >&2
        exit 1
    fi
}

extract_archive "${work_root}/source-host" "${host_source}"
extract_archive "${work_root}/source-ppu" "${ppu_source}"
for source in "${host_source}" "${ppu_source}"; do
    printf '%s  %s\n' "${expected_header_sha}" "${source}/sqlite3.h" | \
        sha256sum --check --status
    grep -Fq 'The author disclaims copyright to this source code.' \
        "${source}/sqlite3.h"
    grep -Eq '^#define SQLITE_VERSION[[:space:]]+"3\.41\.1"$' \
        "${source}/sqlite3.h"
    grep -Eq '^#define SQLITE_VERSION_NUMBER[[:space:]]+3041001$' \
        "${source}/sqlite3.h"
    apply_mutex_patch "${source}"
done

sqlite_definitions=(
    -DSQLITE_OS_OTHER=1
    -DOPENMW_PS3_SQLITE_PTHREAD_MUTEX=1
    -DSQLITE_THREADSAFE=1
    -DSQLITE_OMIT_WAL=1
    -DSQLITE_MAX_MMAP_SIZE=0
    -DSQLITE_TEMP_STORE=2
    -DSQLITE_OMIT_LOAD_EXTENSION=1
)
common_cflags=(
    -std=gnu11
    -O2
    -g0
    -Wall
    -Wextra
    -Werror
    -Wno-unused-parameter
    -ffunction-sections
    -fdata-sections
    "${sqlite_definitions[@]}"
)

cc "${common_cflags[@]}" -pthread -c "${host_source}/sqlite3.c" \
    -o "${host_build}/sqlite3.o"
ar rcs "${host_build}/libsqlite3.a" "${host_build}/sqlite3.o"
ranlib "${host_build}/libsqlite3.a"

sanitize_flags=(-fsanitize=address,undefined -fno-omit-frame-pointer)
cc "${common_cflags[@]}" "${sanitize_flags[@]}" -pthread \
    -c "${host_source}/sqlite3.c" -o "${sanitize_build}/sqlite3.o"
ar rcs "${sanitize_build}/libsqlite3.a" "${sanitize_build}/sqlite3.o"
ranlib "${sanitize_build}/libsqlite3.a"

ppu_cflags=(
    "${common_cflags[@]}"
    -mcpu=cell
    -mhard-float
    -fmodulo-sched
    -mminimal-toc
    -DINCLUDE_NP=1
    -I
    "${pthread_prefix}/include"
    -I
    "${PSL1GHT}/ppu/include"
)
"${PS3DEV}/ppu/bin/ppu-gcc" "${ppu_cflags[@]}" \
    -c "${ppu_source}/sqlite3.c" -o "${ppu_build}/sqlite3.o"
"${PS3DEV}/ppu/bin/ppu-ar" rcs "${ppu_build}/libsqlite3.a" \
    "${ppu_build}/sqlite3.o"
"${PS3DEV}/ppu/bin/ppu-ranlib" "${ppu_build}/libsqlite3.a"
python3 "${root}/tools/audit_ppu_archive_toc.py" \
    --objdump "${PS3DEV}/ppu/bin/ppu-objdump" \
    --max-toc-bytes 8 \
    --require-toc1 \
    "${ppu_build}/libsqlite3.a" \
    | tee "${work_root}/ppu-toc-audit.txt"

for prefix in "${host_prefix}" "${ppu_prefix}"; do
    cmake -E make_directory "${prefix}/include" "${prefix}/lib"
done
cmake -E copy "${host_source}/sqlite3.h" "${host_prefix}/include/sqlite3.h"
cmake -E copy "${host_source}/sqlite3ext.h" "${host_prefix}/include/sqlite3ext.h"
cmake -E copy "${host_build}/libsqlite3.a" "${host_prefix}/lib/libsqlite3.a"
cmake -E copy "${ppu_source}/sqlite3.h" "${ppu_prefix}/include/sqlite3.h"
cmake -E copy "${ppu_source}/sqlite3ext.h" "${ppu_prefix}/include/sqlite3ext.h"
cmake -E copy "${ppu_build}/libsqlite3.a" "${ppu_prefix}/lib/libsqlite3.a"

for prefix in "${host_prefix}" "${ppu_prefix}"; do
    [[ -s "${prefix}/include/sqlite3.h" ]]
    [[ -s "${prefix}/lib/libsqlite3.a" ]]
done
ppu_nm_output="$("${PS3DEV}/ppu/bin/ppu-nm" -g --defined-only \
    "${ppu_prefix}/lib/libsqlite3.a")"
for symbol in sqlite3_open_v2 sqlite3_prepare_v2 sqlite3_bind_blob \
        sqlite3_step sqlite3_close_v2 sqlite3_initialize; do
    grep -Eq " [TDB] ${symbol}$" <<< "${ppu_nm_output}"
done

common_host_args=(
    -DBUILD_TESTING=ON
    -DCMAKE_BUILD_TYPE=Release
    -DOPENMW_PS3_BUILD_LUA_PROBE=ON
    -DOPENMW_PS3_LUA_STARTUP_LEVEL=6
    "-DOPENMW_PS3_LUA_INCLUDE_DIR=${lua_host_prefix}/include"
    "-DOPENMW_PS3_LUA_LIBRARY=${lua_host_prefix}/lib/liblua.a"
    -DOPENMW_PS3_BUILD_SQLITE_PROBE=ON
    -DOPENMW_PS3_SQLITE_STARTUP_LEVEL=6
    "-DOPENMW_PS3_SQLITE_INCLUDE_DIR=${host_prefix}/include"
    "-DOPENMW_PS3_SQLITE_LIBRARY=${host_prefix}/lib/libsqlite3.a"
)
cmake -S "${root}" -B "${host_contract}" -G Ninja \
    "${common_host_args[@]}"
cmake --build "${host_contract}" --parallel "${jobs}"
ctest --test-dir "${host_contract}" --output-on-failure
host_probe="${host_contract}/platform/ps3/deps/openmw_ps3_sqlite_probe"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" | tee \
    "${host_contract}/openmw_ps3_sqlite_probe.txt"
grep -Fq 'sqlite_result passed=1 static=1 version_ok=1 thread=1 vfs=1 memory=1 file=1 transaction=1 locking=1 integrity=1 errors=1 cleanup=1 version=3041001 page_size=4096 rows=1' \
    <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"
grep -Fq 'OPENMW_PS3_WP455_SQLITE_END failures=0' <<< "${host_result}"

cmake -S "${root}" -B "${sanitize_contract}" -G Ninja \
    "${common_host_args[@]}" \
    "-DOPENMW_PS3_SQLITE_LIBRARY=${sanitize_build}/libsqlite3.a" \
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
        -DOPENMW_PS3_BUILD_SQLITE_PROBE=ON \
        -DOPENMW_PS3_SQLITE_STARTUP_LEVEL="${level}" \
        -DOPENMW_PS3_SQLITE_INCLUDE_DIR="${host_prefix}/include" \
        -DOPENMW_PS3_SQLITE_LIBRARY="${host_prefix}/lib/libsqlite3.a"
    cmake --build "${diagnostic_build}" --target openmw_ps3_sqlite_probe \
        --parallel "${jobs}"
    diagnostic_probe="${diagnostic_build}/platform/ps3/deps/openmw_ps3_sqlite_probe"
    set +e
    diagnostic_result="$("${diagnostic_probe}" 2>&1)"
    diagnostic_status=$?
    set -e
    [[ "${diagnostic_status}" -ne 0 ]]
    grep -Fq 'sqlite_result passed=0' <<< "${diagnostic_result}"
    grep -Fq 'OPENMW_PS3_WP455_SQLITE_END failures=1' <<< "${diagnostic_result}"
done

cmake -S "${root}" -B "${ppu_contract}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_SQLITE_PROBE=ON \
    -DOPENMW_PS3_SQLITE_STARTUP_LEVEL=6 \
    -DOPENMW_PS3_SQLITE_INCLUDE_DIR="${ppu_prefix}/include" \
    -DOPENMW_PS3_SQLITE_LIBRARY="${ppu_prefix}/lib/libsqlite3.a" \
    -DOPENMW_PS3_SQLITE_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a"
cmake --build "${ppu_contract}" --target openmw_ps3_sqlite_probe \
    --parallel "${jobs}"

ppu_probe="${ppu_contract}/platform/ps3/deps/openmw_ps3_sqlite_probe.elf"
size_file="${ppu_contract}/openmw_ps3_sqlite_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" | tee "${size_file}"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${size_file}")"
ppu_total="$(awk 'NR == 2 { print $4 }' "${size_file}")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 524288 ]]
[[ "${ppu_total}" =~ ^[0-9]+$ && "${ppu_total}" -lt 2097152 ]]

OPENMW_PS3_SQLITE_BUILD_DIR="${ppu_contract}" \
OPENMW_PS3_SQLITE_STAGE_DIR="${root}/build/wp455-sqlite-rpcs3" \
    bash "${root}/scripts/package-sqlite-probe.sh"

sha256sum \
    "${archive}" \
    "${host_source}/sqlite3.h" \
    "${patch_file}" \
    "${root}/overlays/sqlite-3.41.1/openmw-ps3-vfs.cpp" \
    "${root}/overlays/sqlite-3.41.1/openmw-ps3-vfs.hpp" \
    "${host_prefix}/lib/libsqlite3.a" \
    "${ppu_prefix}/lib/libsqlite3.a" \
    "${host_probe}" \
    "${ppu_probe}" | tee "${work_root}/wp455-sha256.txt"

printf '%s\n' \
    'WP-455 SQLite3 native VFS runtime contract passed:' \
    '  version: 3.41.1 amalgamation 3410100' \
    '  build: static, threadsafe pthread mutexes, WAL/load extensions/mmap omitted' \
    '  Cell archive: -mminimal-toc audited at 8 bytes maximum per .toc section' \
    '  VFS: native POSIX/LV2 files, DELETE journal, in-process path locks' \
    "  semantic hash: ${expected_semantic_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  PPU total: ${ppu_total} bytes" \
    "  Cell prefix: ${ppu_prefix}" \
    "  RPCS3-ready stage: ${root}/build/wp455-sqlite-rpcs3"
