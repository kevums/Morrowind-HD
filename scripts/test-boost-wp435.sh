#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
cache_home="${XDG_CACHE_HOME:-${HOME}/.cache}"
work_root="${OPENMW_PS3_BOOST_WORK_ROOT:-${cache_home}/openmw-ps3/wp435-boost}"
download_dir="${work_root}/downloads"
archive="${download_dir}/boost_1_75_0.tar.gz"
source_dir="${work_root}/source/boost_1_75_0"
host_build="${work_root}/build-host"
ppu_build="${work_root}/build-ppu"
host_prefix="${work_root}/prefix-host"
ppu_prefix="${work_root}/prefix-ppu"
host_contract="${work_root}/contract-host"
sanitize_contract="${work_root}/contract-host-sanitize"
ppu_contract="${work_root}/contract-ppu"
overlay="${root}/overlays/boost-1.75.0/wp435-cell-runtime.patch"
expected_archive_sha="aeb26f80e80945e82ee93e5939baebdca47b9dee80a07d3144be1e1a6a66dd6a"
expected_archive_bytes="143817536"
expected_semantic_hash="c0ca5cb1a89e08b1"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export OPENMW_PS3_REPO_ROOT="${root}"

if [[ "${root}" == *' '* || "${work_root}" == *' '* ]]; then
    printf 'WP-435 repository and work roots must not contain spaces:\n  %s\n  %s\n' \
        "${root}" "${work_root}" >&2
    exit 2
fi
mkdir -p "${download_dir}" "${work_root}/source"

if [[ ! -s "${archive}" ]]; then
    curl --fail --location --retry 3 \
        'https://archives.boost.io/release/1.75.0/source/boost_1_75_0.tar.gz' \
        --output "${archive}"
fi
[[ "$(stat -c '%s' "${archive}")" == "${expected_archive_bytes}" ]]
printf '%s  %s\n' "${expected_archive_sha}" "${archive}" | sha256sum --check --status

if [[ ! -d "${source_dir}" ]]; then
    tar -xzf "${archive}" -C "${work_root}/source"
fi
[[ -f "${source_dir}/LICENSE_1_0.txt" ]]
grep -Fq '#define BOOST_VERSION 107500' "${source_dir}/boost/version.hpp"

if patch --directory="${source_dir}" --strip=1 --dry-run \
        --input="${overlay}" >/dev/null; then
    patch --directory="${source_dir}" --strip=1 --input="${overlay}"
elif patch --directory="${source_dir}" --strip=1 --reverse --dry-run \
        --input="${overlay}" >/dev/null; then
    :
else
    printf 'WP-435 Boost overlay is neither cleanly applicable nor already applied\n' >&2
    exit 1
fi

if [[ ! -x "${source_dir}/b2" ]]; then
    (cd "${source_dir}" && ./bootstrap.sh --with-toolset=gcc)
fi

common_b2=(
    --with-iostreams
    --with-program_options
    variant=release
    link=static
    threading=multi
    cxxstd=20
    --layout=system
)
(cd "${source_dir}" && ./b2 \
    "--build-dir=${host_build}" \
    "--prefix=${host_prefix}" \
    "${common_b2[@]}" \
    toolset=gcc install "-j${jobs}")

(cd "${source_dir}" && ./b2 \
    "--user-config=${root}/config/boost/wp435-user-config.jam" \
    "--build-dir=${ppu_build}" \
    "--prefix=${ppu_prefix}" \
    "${common_b2[@]}" \
    toolset=gcc-ps3 \
    target-os=elf \
    architecture=power \
    address-model=64 \
    binary-format=elf \
    abi=sysv \
    runtime-link=static \
    -sNO_ZLIB=1 \
    -sNO_BZIP2=1 \
    -sNO_LZMA=1 \
    -sNO_ZSTD=1 \
    -sNO_MAPPED_FILE=1 \
    install "-j${jobs}")

for prefix in "${host_prefix}" "${ppu_prefix}"; do
    [[ -s "${prefix}/include/boost/version.hpp" ]]
    [[ -s "${prefix}/lib/libboost_iostreams.a" ]]
    [[ -s "${prefix}/lib/libboost_program_options.a" ]]
done

macro_text="$("${PS3DEV}/ppu/bin/ppu-g++" \
    -I "${ppu_prefix}/include" \
    -I "${PS3DEV}/portlibs/ppu/include" \
    -I "${root}/platform/ps3/toolchain" \
    -D_GLIBCXX_HAS_GTHREADS=1 \
    -D_GLIBCXX_USE_PTHREAD_RWLOCK_T=1 \
    -D_GLIBCXX_USE_SCHED_YIELD=1 \
    -include boost/config.hpp -include boost/version.hpp \
    -dM -E -x c++ /dev/null)"
grep -Fq '#define BOOST_VERSION 107500' <<< "${macro_text}"
grep -Fq '#define BOOST_PLATFORM "PSL1GHT Cell PPU"' <<< "${macro_text}"
grep -Fq '#define BOOST_HAS_THREADS' <<< "${macro_text}"
grep -Fq '#define BOOST_HAS_PTHREADS' <<< "${macro_text}"
if grep -Fq '#define BOOST_DISABLE_THREADS' <<< "${macro_text}"; then
    printf 'Cell Boost unexpectedly disabled threading\n' >&2
    exit 1
fi
"${PS3DEV}/ppu/bin/ppu-nm" --defined-only \
    "${ppu_prefix}/lib/libboost_iostreams.a" | c++filt | \
    grep -F 'boost::iostreams::file_descriptor::seek(long long, std::_Ios_Seekdir)' \
        >/dev/null

pthread_prefix="${OPENMW_PS3_BOOST_PTHREAD_PREFIX:-${cache_home}/openmw-ps3/wp395-final/pthread-prefix}"
gthread_library="${OPENMW_PS3_BOOST_GTHREAD_LIBRARY:-${cache_home}/openmw-ps3/wp395-final/supplement/libopenmw_ps3_gthread.a}"
[[ -s "${pthread_prefix}/lib/libpthread.a" ]]
[[ -s "${gthread_library}" ]]

common_host_args=(
    -DBUILD_TESTING=ON
    -DCMAKE_BUILD_TYPE=Release
    -DOPENMW_PS3_BUILD_BOOST_PROBE=ON
    "-DOPENMW_PS3_BOOST_INCLUDE_DIR=${host_prefix}/include"
    "-DOPENMW_PS3_BOOST_IOSTREAMS_LIBRARY=${host_prefix}/lib/libboost_iostreams.a"
    "-DOPENMW_PS3_BOOST_PROGRAM_OPTIONS_LIBRARY=${host_prefix}/lib/libboost_program_options.a"
)
cmake -S "${root}" -B "${host_contract}" -G Ninja \
    "${common_host_args[@]}"
cmake --build "${host_contract}" --parallel "${jobs}"
ctest --test-dir "${host_contract}" --output-on-failure
host_probe="${host_contract}/platform/ps3/deps/openmw_ps3_boost_probe"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" | tee \
    "${host_contract}/openmw_ps3_boost_probe.txt"
grep -Fq 'boost_result passed=1 version=107500 platform=1 threads=1 pthreads=1 command_line=1 config_file=1 invalid_option=1 iostreams=1 payload_bytes=32' \
    <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"

cmake -S "${root}" -B "${sanitize_contract}" -G Ninja \
    "${common_host_args[@]}" \
    '-DCMAKE_C_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_CXX_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_EXE_LINKER_FLAGS=-fsanitize=address,undefined'
cmake --build "${sanitize_contract}" --parallel "${jobs}"
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1 \
    ctest --test-dir "${sanitize_contract}" --output-on-failure

cmake -S "${root}" -B "${ppu_contract}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_BOOST_PROBE=ON \
    -DOPENMW_PS3_BOOST_INCLUDE_DIR="${ppu_prefix}/include" \
    -DOPENMW_PS3_BOOST_IOSTREAMS_LIBRARY="${ppu_prefix}/lib/libboost_iostreams.a" \
    -DOPENMW_PS3_BOOST_PROGRAM_OPTIONS_LIBRARY="${ppu_prefix}/lib/libboost_program_options.a" \
    -DOPENMW_PS3_GTHREAD_INCLUDE_DIR="${root}/platform/ps3/toolchain" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY="${gthread_library}" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a"
cmake --build "${ppu_contract}" --target openmw_ps3_boost_probe \
    --parallel "${jobs}"

ppu_probe="${ppu_contract}/platform/ps3/deps/openmw_ps3_boost_probe.elf"
size_file="${ppu_contract}/openmw_ps3_boost_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" | tee "${size_file}"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${size_file}")"
ppu_total="$(awk 'NR == 2 { print $4 }' "${size_file}")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 524288 ]]
[[ "${ppu_total}" =~ ^[0-9]+$ && "${ppu_total}" -lt 3145728 ]]

OPENMW_PS3_BOOST_BUILD_DIR="${ppu_contract}" \
OPENMW_PS3_BOOST_STAGE_DIR="${root}/build/wp435-boost-rpcs3" \
    bash "${root}/scripts/package-boost-probe.sh"

sha256sum \
    "${archive}" \
    "${overlay}" \
    "${host_prefix}/lib/libboost_iostreams.a" \
    "${host_prefix}/lib/libboost_program_options.a" \
    "${ppu_prefix}/lib/libboost_iostreams.a" \
    "${ppu_prefix}/lib/libboost_program_options.a" \
    "${host_probe}" \
    "${ppu_probe}" | tee "${work_root}/wp435-sha256.txt"

printf '%s\n' \
    'WP-435 Boost runtime contract passed:' \
    '  version: 1.75.0' \
    '  compiled components: iostreams program_options' \
    '  mapped-file backend: excluded on Cell (not used by OpenMW)' \
    '  Cell language ABI: gnu++20' \
    "  semantic hash: ${expected_semantic_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  PPU total: ${ppu_total} bytes" \
    "  Cell prefix: ${ppu_prefix}" \
    "  RPCS3-ready stage: ${root}/build/wp435-boost-rpcs3"
