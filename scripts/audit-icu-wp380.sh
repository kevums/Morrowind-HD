#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
revision="release-70-1"
archive="${root}/vendor-cache/icu-${revision}.zip"
source_root="${root}/build/wp380-icu-src"
source_dir="${source_root}/icu-${revision}"
host_build="${root}/build/wp380-icu-host"
ppu_build="${root}/build/wp380-icu-ppu"
source_url="https://github.com/unicode-org/icu/archive/refs/tags/${revision}.zip"
expected_md5="49d5e2e5bab93ae1a4b56e916150544c"
expected_sha512="89c072d13638fc344c9b6ae70093ca15eb3bf55c64986d3c92bb43f7432dc63d4796f6f43ee717b40d500859eee30d7b7b740bd68c9b36224ea7b2eea384c72a"
jobs="${JOBS:-2}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/ppu/bin:${PATH}"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

mkdir -p "${root}/vendor-cache"
if [[ ! -f "${archive}" ]]; then
    curl --fail --location --output "${archive}" "${source_url}"
fi
printf '%s  %s\n' "${expected_md5}" "${archive}" | md5sum --check --status
printf '%s  %s\n' "${expected_sha512}" "${archive}" | sha512sum --check --status

if [[ ! -f "${source_dir}/icu4c/source/configure" ]]; then
    mkdir -p "${source_root}"
    cmake -E chdir "${source_root}" cmake -E tar xf "${archive}"
fi

# ICU's generated make/configure files split a space-bearing source path.
# Keep a deterministic alias so an incremental build remains usable after the
# temporary link is recreated in a later WSL session.
alias_parent="${TMPDIR:-/tmp}/openmw-ps3-wp380-${UID}"
alias_root="${alias_parent}/repo"
mkdir -p "${alias_parent}"
if [[ -L "${alias_root}" ]]; then
    unlink "${alias_root}"
elif [[ -e "${alias_root}" ]]; then
    printf 'Refusing to replace non-symlink alias path: %s\n' "${alias_root}" >&2
    exit 2
fi
ln -s "${root}" "${alias_root}"
trap 'unlink "${alias_root}" 2>/dev/null || true; rmdir "${alias_parent}" 2>/dev/null || true' EXIT

alias_source="${alias_root}/build/wp380-icu-src/icu-${revision}/icu4c/source"
alias_host_build="${alias_root}/build/wp380-icu-host"
alias_ppu_build="${alias_root}/build/wp380-icu-ppu"
alias_host_prefix="${alias_root}/build/wp380-host-prefix"
alias_ppu_prefix="${alias_root}/build/wp380-ppu-prefix"
alias_filter="${alias_root}/upstream/openmw/extern/icufilters.json"

mkdir -p "${host_build}"
(
    cd "${alias_host_build}"
    env ICU_DATA_FILTER_FILE="${alias_filter}" \
        "${alias_source}/configure" \
        --prefix="${alias_host_prefix}" \
        --enable-static \
        --disable-shared \
        --disable-tests \
        --disable-samples \
        --disable-icuio \
        --disable-extras
    make -j"${jobs}"
)

for archive_name in libicuuc.a libicui18n.a libicudata.a; do
    test -s "${host_build}/lib/${archive_name}"
done

mkdir -p "${ppu_build}"
(
    cd "${alias_ppu_build}"
    env \
        ICU_DATA_FILTER_FILE="${alias_filter}" \
        CC=ppu-gcc \
        CXX=ppu-g++ \
        CPPFLAGS="-I${PS3DEV}/portlibs/ppu/include" \
        LDFLAGS="-L${PS3DEV}/portlibs/ppu/lib" \
        icu_cv_host_frag=mh-linux \
        "${alias_source}/configure" \
        --prefix="${alias_ppu_prefix}" \
        --enable-static \
        --disable-shared \
        --disable-tests \
        --disable-samples \
        --disable-icuio \
        --disable-extras \
        --disable-tools \
        --host=powerpc64-ps3-elf \
        --with-cross-build="${alias_host_build}"
)

grep -q '^ac_cv_c_bigendian=yes$' "${ppu_build}/config.log"
grep -q '^ac_cv_lib_pthread_pthread_attr_init=yes$' "${ppu_build}/config.log"
grep -q '^icu_cv_host_frag=mh-linux$' "${ppu_build}/config.log"

thread_model="$(ppu-g++ -v 2>&1 | sed -n 's/^Thread model: //p')"
if [[ "${thread_model}" != "single" ]]; then
    printf 'Thread model changed to %s; rerun WP-380 certification.\n' "${thread_model:-unknown}" >&2
    exit 3
fi

set +e
make -C "${alias_ppu_build}" -j"${jobs}" 2>&1 \
    | tee "${ppu_build}/wp380-target-build.log"
make_status="${PIPESTATUS[0]}"
set -e

if [[ "${make_status}" -eq 0 ]]; then
    printf 'Target ICU now builds; WP-380 thread-gate certificate is stale.\n' >&2
    exit 4
fi
grep -q "'mutex' is not a member of 'std'" "${ppu_build}/wp380-target-build.log"
grep -q 'common/umutex.h:243' "${ppu_build}/wp380-target-build.log"

printf '%s\n' \
    'WP-380 boundary reproduced:' \
    '  host ICU 70.1 tools/data: passed' \
    '  PPU big-endian configure + pthread C link: passed' \
    '  PPU libstdc++ thread model: single' \
    '  target ICU: blocked at missing std::mutex (expected current gate)'
