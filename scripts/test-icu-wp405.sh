#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
revision="release-70-1"
archive="${root}/vendor-cache/icu-${revision}.zip"
source_url="https://github.com/unicode-org/icu/archive/refs/tags/${revision}.zip"
archive_bytes="70539707"
archive_md5="49d5e2e5bab93ae1a4b56e916150544c"
archive_sha512="89c072d13638fc344c9b6ae70093ca15eb3bf55c64986d3c92bb43f7432dc63d4796f6f43ee717b40d500859eee30d7b7b740bd68c9b36224ea7b2eea384c72a"
expected_semantic_hash="1683019bc849d934"
work_root="${OPENMW_PS3_ICU_WORK_ROOT:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp405-icu-${UID}}"
source_root="${work_root}/source"
source_dir="${source_root}/icu-${revision}/icu4c/source"
host_build="${work_root}/host"
host_prefix="${work_root}/host-prefix"
ppu_build="${work_root}/ppu"
ppu_prefix="${work_root}/ppu-prefix"
ppu_data_dir="${work_root}/ppu-data"
host_contract_build="${work_root}/contract-host"
ppu_contract_build="${work_root}/contract-ppu"
gthread_work_root="${OPENMW_PS3_GTHREAD_WORK_ROOT:-${work_root}/gthread}"
pthread_prefix="${OPENMW_PS3_ICU_PTHREAD_PREFIX:-${gthread_work_root}/pthread-prefix}"
gthread_library="${OPENMW_PS3_ICU_GTHREAD_LIBRARY:-${gthread_work_root}/supplement/libopenmw_ps3_gthread.a}"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/ppu/bin:${PATH}"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

if [[ "${work_root}" == *' '* ]]; then
    printf 'WP-405 work root must not contain spaces: %s\n' "${work_root}" >&2
    exit 2
fi

mkdir -p "${root}/vendor-cache" "${work_root}"
if [[ ! -f "${archive}" ]]; then
    curl --fail --location --output "${archive}" "${source_url}"
fi
[[ "$(stat --format='%s' "${archive}")" == "${archive_bytes}" ]] || {
    printf 'Unexpected ICU archive size: %s\n' "${archive}" >&2
    exit 1
}
printf '%s  %s\n' "${archive_md5}" "${archive}" \
    | md5sum --check --status
printf '%s  %s\n' "${archive_sha512}" "${archive}" \
    | sha512sum --check --status

if [[ ! -f "${pthread_prefix}/lib/libpthread.a" \
    || ! -f "${gthread_library}" ]]; then
    OPENMW_PS3_GTHREAD_WORK_ROOT="${gthread_work_root}" \
    OPENMW_PS3_GTHREAD_HOST_BUILD="${gthread_work_root}/contract-host" \
    OPENMW_PS3_GTHREAD_PPU_BUILD="${gthread_work_root}/contract-ppu" \
        bash "${root}/scripts/test-gthread-wp395.sh"
fi
[[ -f "${pthread_prefix}/include/pthread.h" ]] || {
    printf 'Missing WP-395 pthread headers: %s\n' "${pthread_prefix}" >&2
    exit 1
}
[[ -f "${pthread_prefix}/lib/libpthread.a" ]] || {
    printf 'Missing WP-395 pthread archive: %s\n' "${pthread_prefix}" >&2
    exit 1
}
[[ -f "${gthread_library}" ]] || {
    printf 'Missing WP-395 gthread supplement: %s\n' "${gthread_library}" >&2
    exit 1
}

if [[ ! -f "${source_dir}/configure" ]]; then
    mkdir -p "${source_root}"
    cmake -E chdir "${source_root}" cmake -E tar xf "${archive}"
fi

repo_alias="${work_root}/repo"
if [[ -L "${repo_alias}" ]]; then
    [[ "$(realpath "${repo_alias}")" == "${root}" ]] || {
        printf 'WP-405 repository alias points elsewhere: %s\n' "${repo_alias}" >&2
        exit 2
    }
elif [[ -e "${repo_alias}" ]]; then
    printf 'Refusing non-symlink repository alias: %s\n' "${repo_alias}" >&2
    exit 2
else
    ln -s "${root}" "${repo_alias}"
fi
filter="${repo_alias}/upstream/openmw/extern/icufilters.json"

mkdir -p "${host_build}"
(
    cd "${host_build}"
    export ICU_DATA_FILTER_FILE="${filter}"
    "${source_dir}/configure" \
        --prefix="${host_prefix}" \
        --enable-static \
        --disable-shared \
        --disable-tests \
        --disable-samples \
        --disable-icuio \
        --disable-extras \
        --with-data-packaging=archive
    make --jobs="${jobs}"
)

host_data="${host_build}/data/out/icudt70l.dat"
for required in \
    "${host_build}/lib/libicuuc.a" \
    "${host_build}/lib/libicui18n.a" \
    "${host_build}/stubdata/libicudata.a" \
    "${host_build}/bin/icupkg" \
    "${host_data}"; do
    [[ -s "${required}" ]] || { printf 'Missing host ICU output: %s\n' "${required}" >&2; exit 1; }
done

target_cppflags="-I${repo_alias}/platform/ps3/toolchain -I${pthread_prefix}/include -I${PS3DEV}/ppu/include -D__PSL1GHT__=1 -DINCLUDE_NP=1 -D_GLIBCXX_HAS_GTHREADS=1 -D_GLIBCXX_USE_PTHREAD_RWLOCK_T=1 -D_GLIBCXX_USE_SCHED_YIELD=1"
target_ldflags="-L${pthread_prefix}/lib -L${PS3DEV}/ppu/lib"
target_libs="${gthread_library} ${pthread_prefix}/lib/libpthread.a -lrt -llv2 -lm"

mkdir -p "${ppu_build}"
(
    cd "${ppu_build}"
    export ICU_DATA_FILTER_FILE="${filter}"
    env \
        CC=ppu-gcc \
        CXX=ppu-g++ \
        CPPFLAGS="${target_cppflags}" \
        CFLAGS="-O2 -std=gnu11" \
        CXXFLAGS="-O2 -std=gnu++11 -mminimal-toc" \
        LDFLAGS="${target_ldflags}" \
        LIBS="${target_libs}" \
        ac_cv_c_bigendian=yes \
        ac_cv_func_popen=no \
        ac_cv_func_strtod_l=no \
        icu_cv_host_frag=mh-linux \
        "${source_dir}/configure" \
        --prefix="${ppu_prefix}" \
        --enable-static \
        --disable-shared \
        --disable-tests \
        --disable-samples \
        --disable-icuio \
        --disable-extras \
        --disable-tools \
        --host=powerpc64-ps3-elf \
        --with-cross-build="${host_build}" \
        --with-data-packaging=archive
    make --jobs="${jobs}"
)

grep -q '^ac_cv_c_bigendian=yes$' "${ppu_build}/config.log"
grep -q '^icu_cv_host_frag=mh-linux$' "${ppu_build}/config.log"
for required in \
    "${ppu_build}/lib/libicuuc.a" \
    "${ppu_build}/lib/libicui18n.a" \
    "${ppu_build}/stubdata/libicudata.a"; do
    [[ -s "${required}" ]] || { printf 'Missing PPU ICU output: %s\n' "${required}" >&2; exit 1; }
done

# ICU's cross data target uses host tools and can retain the host byte order
# even though configure correctly identifies the PPU as big-endian. Make the
# conversion explicit and verify the endian byte in the common-data header.
mkdir -p "${ppu_data_dir}"
ppu_data="${ppu_data_dir}/icudt70b.dat"
"${host_build}/bin/icupkg" -tb "${host_data}" "${ppu_data}"
[[ "$(od -An -t u1 -j 8 -N 1 "${ppu_data}" | tr -d ' ')" == "1" ]] || {
    printf 'PPU ICU package is not marked big-endian: %s\n' "${ppu_data}" >&2
    exit 1
}

cmake -S "${repo_alias}" -B "${host_contract_build}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_ICU_PROBE=ON \
    -DOPENMW_PS3_ICU_INCLUDE_DIR="${source_dir}/common" \
    -DOPENMW_PS3_ICU_I18N_INCLUDE_DIR="${source_dir}/i18n" \
    -DOPENMW_PS3_ICU_I18N_LIBRARY="${host_build}/lib/libicui18n.a" \
    -DOPENMW_PS3_ICU_UC_LIBRARY="${host_build}/lib/libicuuc.a" \
    -DOPENMW_PS3_ICU_DATA_LIBRARY="${host_build}/stubdata/libicudata.a" \
    -DOPENMW_PS3_ICU_RUNTIME_DATA_PATH="${host_data}"
cmake --build "${host_contract_build}" --target openmw_ps3_icu_probe --parallel
ctest --test-dir "${host_contract_build}" --output-on-failure -R '^icu_contract$'

cmake -S "${repo_alias}" -B "${ppu_contract_build}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${repo_alias}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_ICU_PROBE=ON \
    -DOPENMW_PS3_ICU_INCLUDE_DIR="${source_dir}/common" \
    -DOPENMW_PS3_ICU_I18N_INCLUDE_DIR="${source_dir}/i18n" \
    -DOPENMW_PS3_ICU_I18N_LIBRARY="${ppu_build}/lib/libicui18n.a" \
    -DOPENMW_PS3_ICU_UC_LIBRARY="${ppu_build}/lib/libicuuc.a" \
    -DOPENMW_PS3_ICU_DATA_LIBRARY="${ppu_build}/stubdata/libicudata.a" \
    -DOPENMW_PS3_GTHREAD_INCLUDE_DIR="${repo_alias}/platform/ps3/toolchain" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY="${gthread_library}" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a"
cmake --build "${ppu_contract_build}" --target openmw_ps3_icu_probe --parallel

host_probe="${host_contract_build}/platform/ps3/deps/openmw_ps3_icu_probe"
ppu_probe="${ppu_contract_build}/platform/ps3/deps/openmw_ps3_icu_probe.elf"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" | tee "${host_contract_build}/openmw_ps3_icu_probe.txt"
grep -Fq 'icu_result passed=1' <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" \
    > "${ppu_contract_build}/openmw_ps3_icu_probe.size.txt"

OPENMW_PS3_ICU_BUILD_DIR="${ppu_contract_build}" \
OPENMW_PS3_ICU_DATA_ARCHIVE="${ppu_data}" \
    bash "${root}/scripts/package-icu-probe.sh"

sha256sum \
    "${archive}" \
    "${filter}" \
    "${host_build}/lib/libicui18n.a" \
    "${host_build}/lib/libicuuc.a" \
    "${ppu_build}/lib/libicui18n.a" \
    "${ppu_build}/lib/libicuuc.a" \
    "${ppu_build}/stubdata/libicudata.a" \
    "${ppu_data}" \
    "${host_probe}" \
    "${ppu_probe}" \
    | tee "${work_root}/wp405-sha256.txt"

printf '%s\n' \
    'WP-405 ICU contract passed:' \
    "  ICU source: ${revision}" \
    '  OpenMW filtered host package: little-endian contract passed' \
    '  PPU package: explicit big-endian swap passed' \
    "  host semantic hash: ${expected_semantic_hash}" \
    "  RPCS3-ready stage: ${root}/build/wp405-contract-rpcs3"
