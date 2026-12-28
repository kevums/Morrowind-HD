#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
revision="cf4111050d03b5a580832c58ca98adbee508a07e"
archive="${root}/vendor-cache/pthread-emb-ps3-${revision}.zip"
work_root="${OPENMW_PS3_PTHREAD_WORK_ROOT:-${TMPDIR:-/tmp}/openmw-ps3-wp390-${UID}}"
source_root="${OPENMW_PS3_PTHREAD_SOURCE_ROOT:-${work_root}/source}"
source_dir="${source_root}/pthread-emb-ps3-${revision}"
pthread_build="${source_dir}/src/platform/psl1ght"
pthread_prefix="${OPENMW_PS3_PTHREAD_PREFIX:-${work_root}/prefix}"
host_build="${OPENMW_PS3_PTHREAD_HOST_BUILD:-${root}/build/wp390-contract-host}"
ppu_build="${OPENMW_PS3_PTHREAD_PPU_BUILD:-${root}/build/wp390-contract-ppu}"
patch_file="${root}/overlays/pthread-emb-ps3/wp390-cell-join-value.patch"
source_url="https://github.com/humbertodias/pthread-emb-ps3/archive/${revision}.zip"
expected_bytes="584642"
expected_sha512="b4aa38ad046b2adaa5c33a22f733c91478d726f19444c35e387d9d60e7de72c4b024926b405a3cb545ce2c320c3b50e31c147c798e6ef32afeeb7d4f1624548c"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

# The upstream ppu_rules dependency generator does not quote DEPSDIR. Keep its
# ignored extraction/build in a no-space path even when the repository is not.
if [[ "${source_root}" == *' '* ]]; then
    printf 'pthread source root must not contain spaces: %s\n' \
        "${source_root}" >&2
    exit 2
fi

mkdir -p "${root}/vendor-cache"
if [[ ! -f "${archive}" ]]; then
    curl --fail --location --output "${archive}" "${source_url}"
fi
[[ "$(stat --format='%s' "${archive}")" == "${expected_bytes}" ]] || {
    printf 'Unexpected pthread archive size: %s\n' "${archive}" >&2
    exit 1
}
printf '%s  %s\n' "${expected_sha512}" "${archive}" \
    | sha512sum --check --status

if [[ ! -f "${source_dir}/src/pthread_join.c" ]]; then
    mkdir -p "${source_root}"
    cmake -E chdir "${source_root}" cmake -E tar xf "${archive}"
fi

join_source="${source_dir}/src/pthread_join.c"
bad_join='*(int *)value_ptr = tp->exitStatus;'
fixed_join='*value_ptr = tp->exitStatus;'
if grep -Fq "${bad_join}" "${join_source}"; then
    patch --batch --forward --directory="${source_dir}" -p1 < "${patch_file}"
elif ! grep -Fq "${fixed_join}" "${join_source}"; then
    printf 'pthread_join source matches neither certified state: %s\n' \
        "${join_source}" >&2
    exit 1
fi

make --directory="${pthread_build}" clean
make --directory="${pthread_build}" --jobs="${jobs}"

mkdir -p "${pthread_prefix}/include" "${pthread_prefix}/lib"
cmake -E copy "${pthread_build}/libpthread-psl1ght.a" \
    "${pthread_prefix}/lib/libpthread.a"
cmake -E copy "${source_dir}/src/pthread.h" \
    "${source_dir}/src/semaphore.h" \
    "${source_dir}/src/sched.h" \
    "${source_dir}/src/platform/psl1ght/pte_types.h" \
    "${pthread_prefix}/include"

cmake -S "${root}" -B "${host_build}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_PTHREAD_PROBE=ON
cmake --build "${host_build}" --target openmw_ps3_pthread_probe --parallel
ctest --test-dir "${host_build}" --output-on-failure -R '^pthread_contract$'

cmake -S "${root}" -B "${ppu_build}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_PTHREAD_PROBE=ON \
    -DOPENMW_PS3_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a"
cmake --build "${ppu_build}" --target openmw_ps3_pthread_probe --parallel

host_probe="${host_build}/platform/ps3/deps/openmw_ps3_pthread_probe"
ppu_probe="${ppu_build}/platform/ps3/deps/openmw_ps3_pthread_probe.elf"
"${host_probe}" | tee "${host_build}/openmw_ps3_pthread_probe.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" \
    > "${ppu_build}/openmw_ps3_pthread_probe.size.txt"
sha256sum "${archive}" "${patch_file}" \
    "${pthread_prefix}/include/pthread.h" \
    "${pthread_prefix}/lib/libpthread.a" "${host_probe}" "${ppu_probe}"

installed_pthread="${PS3DEV}/portlibs/ppu/lib/libpthread.a"
if [[ -f "${installed_pthread}" ]]; then
    printf 'Installed comparison only (not selected for the contract):\n'
    sha256sum "${installed_pthread}"
fi
