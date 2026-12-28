#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
pthread_revision="cf4111050d03b5a580832c58ca98adbee508a07e"
gcc_revision="c891d8dc23e1a46ad9f3e757d09e57b500d40044"
pthread_archive="${root}/vendor-cache/pthread-emb-ps3-${pthread_revision}.zip"
gcc_cache="${root}/vendor-cache/gcc-13.2.0-gthread"
work_root="${OPENMW_PS3_GTHREAD_WORK_ROOT:-${TMPDIR:-/tmp}/openmw-ps3-wp395-${UID}}"
pthread_source_root="${work_root}/pthread-source"
pthread_source="${pthread_source_root}/pthread-emb-ps3-${pthread_revision}"
pthread_build="${pthread_source}/src/platform/psl1ght"
pthread_prefix="${OPENMW_PS3_GTHREAD_PTHREAD_PREFIX:-${work_root}/pthread-prefix}"
gcc_source="${work_root}/gcc-source"
supplement_build="${OPENMW_PS3_GTHREAD_SUPPLEMENT_BUILD:-${work_root}/supplement}"
supplement="${supplement_build}/libopenmw_ps3_gthread.a"
host_build="${OPENMW_PS3_GTHREAD_HOST_BUILD:-${root}/build/wp395-contract-host}"
ppu_build="${OPENMW_PS3_GTHREAD_PPU_BUILD:-${root}/build/wp395-contract-ppu}"
pthread_join_patch="${root}/overlays/pthread-emb-ps3/wp390-cell-join-value.patch"
pthread_runtime_patch="${root}/overlays/pthread-emb-ps3/wp395-gthread-runtime.patch"
pthread_early_init_patch="${root}/overlays/pthread-emb-ps3/wp760-early-pthread-init.patch"
pthread_url="https://github.com/humbertodias/pthread-emb-ps3/archive/${pthread_revision}.zip"
pthread_bytes="584642"
pthread_sha512="b4aa38ad046b2adaa5c33a22f733c91478d726f19444c35e387d9d60e7de72c4b024926b405a3cb545ce2c320c3b50e31c147c798e6ef32afeeb7d4f1624548c"
gcc_raw="https://raw.githubusercontent.com/gcc-mirror/gcc/${gcc_revision}"
expected_semantic_hash="70122d8da7ca2086"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

if [[ "${work_root}" == *' '* ]]; then
    printf 'WP-395 work root must not contain spaces: %s\n' "${work_root}" >&2
    exit 2
fi

ppu_cxx="${PS3DEV}/ppu/bin/ppu-g++"
ppu_ar="${PS3DEV}/ppu/bin/ppu-ar"
ppu_ranlib="${PS3DEV}/ppu/bin/ppu-ranlib"
[[ "$("${ppu_cxx}" -dumpfullversion)" == "13.2.0" ]] || {
    printf 'WP-395 requires the pinned GCC 13.2.0 compiler\n' >&2
    exit 1
}
[[ "$("${ppu_cxx}" -dumpmachine)" == "powerpc64-ps3-elf" ]] || {
    printf 'WP-395 requires the powerpc64-ps3-elf target\n' >&2
    exit 1
}

mkdir -p "${root}/vendor-cache" "${gcc_cache}"
if [[ ! -f "${pthread_archive}" ]]; then
    curl --fail --location --output "${pthread_archive}" "${pthread_url}"
fi
[[ "$(stat --format='%s' "${pthread_archive}")" == "${pthread_bytes}" ]] || {
    printf 'Unexpected pthread archive size: %s\n' "${pthread_archive}" >&2
    exit 1
}
printf '%s  %s\n' "${pthread_sha512}" "${pthread_archive}" \
    | sha512sum --check --status

gcc_sources=(
    "thread.cc|libstdc%2B%2B-v3/src/c%2B%2B11/thread.cc|1b90f9ede4532632eac2b85bfab07976cf57d252a216bdfb38a0a712a6d3cc63"
    "mutex.cc|libstdc%2B%2B-v3/src/c%2B%2B11/mutex.cc|8d613764b3a606ec3348b40c58a96dac4ed750a0f915a68788971b9b934cd375"
    "condition_variable.cc|libstdc%2B%2B-v3/src/c%2B%2B11/condition_variable.cc|f765fe56ab6f38c88522db76cdca3a8286e0a0fca9e88e4cd212ec45a6365c2b"
    "future.cc|libstdc%2B%2B-v3/src/c%2B%2B11/future.cc|eaddadd67a51fe57f34d46b2f28c5e3f06b4b4cba4e6cb60d86edfa6b51c9eb4"
    "compatibility-thread-c++0x.cc|libstdc%2B%2B-v3/src/c%2B%2B11/compatibility-thread-c%2B%2B0x.cc|28d7be94d7e7715c5eedb304c70467e8ecb80a4e0452ade001a3663759235bed"
    "atexit_thread.cc|libstdc%2B%2B-v3/libsupc%2B%2B/atexit_thread.cc|08d493a4315b89891e1fad3e9b7df4bd6378cfb7fb3f8c9350efad5c617de393"
)

mkdir -p "${gcc_source}"
for source_record in "${gcc_sources[@]}"; do
    IFS='|' read -r source_name source_path source_hash <<< "${source_record}"
    cached_source="${gcc_cache}/${source_name}"
    if [[ ! -f "${cached_source}" ]]; then
        curl --fail --location \
            --output "${cached_source}" "${gcc_raw}/${source_path}"
    fi
    printf '%s  %s\n' "${source_hash}" "${cached_source}" \
        | sha256sum --check --status
    cmake -E copy_if_different "${cached_source}" "${gcc_source}/${source_name}"
done

if [[ ! -f "${pthread_source}/src/pthread_join.c" ]]; then
    mkdir -p "${pthread_source_root}"
    cmake -E chdir "${pthread_source_root}" cmake -E tar xf "${pthread_archive}"
fi

join_source="${pthread_source}/src/pthread_join.c"
runtime_source="${pthread_source}/src/platform/psl1ght/psl1ght_osal.c"
relative_time_source="${pthread_source}/src/pte_relmillisecs.c"
if grep -Fq '*(int *)value_ptr = tp->exitStatus;' "${join_source}"; then
    patch --batch --forward --fuzz=0 --directory="${pthread_source}" -p1 \
        < "${pthread_join_patch}"
fi
if ! grep -Fq '#define OPENMW_PS3_GTHREAD_RUNTIME 1' "${runtime_source}" \
    && ! grep -Fq 'pte_threadDestroy (thread);' "${join_source}"; then
    patch --batch --forward --fuzz=0 --directory="${pthread_source}" -p1 \
        < "${pthread_runtime_patch}"
elif ! grep -Fq '#define OPENMW_PS3_GTHREAD_RUNTIME 1' "${runtime_source}" \
    || ! grep -Fq 'pte_threadDestroy (thread);' "${join_source}"; then
    printf 'WP-395 source has a partially applied runtime overlay; use a clean work root\n' >&2
    exit 1
fi
if grep -Fq 'void __attribute__((constructor)) pthread_setup(void)' \
    "${runtime_source}"; then
    patch --batch --forward --fuzz=0 --directory="${pthread_source}" -p1 \
        < "${pthread_early_init_patch}"
elif ! grep -Fq 'void __attribute__((constructor(83))) pthread_setup(void)' \
    "${runtime_source}"; then
    printf 'WP-760 pthread early-init overlay is absent or partially applied\n' >&2
    exit 1
fi

grep -Fq '*value_ptr = tp->exitStatus;' "${join_source}"
grep -Fq 'pte_threadDestroy (thread);' "${join_source}"
grep -Fq '#define OPENMW_PS3_GTHREAD_RUNTIME 1' "${runtime_source}"
grep -Fq 'psl1ghtAttr = THREAD_JOINABLE;' "${runtime_source}"
grep -Fq 'return sysThreadJoin (threadHandle, &result) == 0' "${runtime_source}"
grep -Fq 'timeoutUsecs = (u64) *pTimeoutMsecs * 1000;' "${runtime_source}"
grep -Fq 'void __attribute__((constructor(83))) pthread_setup(void)' \
    "${runtime_source}"
grep -Fq 'long long tmpCurrMilliseconds;' "${relative_time_source}"

make --directory="${pthread_build}" clean
make --directory="${pthread_build}" --jobs="${jobs}"
mkdir -p "${pthread_prefix}/include" "${pthread_prefix}/lib"
cmake -E copy "${pthread_build}/libpthread-psl1ght.a" \
    "${pthread_prefix}/lib/libpthread.a"
cmake -E copy "${pthread_source}/src/pthread.h" \
    "${pthread_source}/src/semaphore.h" \
    "${pthread_source}/src/sched.h" \
    "${pthread_source}/src/platform/psl1ght/pte_types.h" \
    "${pthread_prefix}/include"

mkdir -p "${supplement_build}"
supplement_objects=()
gthread_flags=(
    -std=gnu++20
    -O2
    -g
    -mcpu=cell
    -mhard-float
    -fmodulo-sched
    -ffunction-sections
    -fdata-sections
    -fno-strict-aliasing
    -fno-implicit-templates
    -D__PSL1GHT__=1
    -DINCLUDE_NP=1
    -D_GLIBCXX11_USE_C99_STDIO
    -D_GLIBCXX_HAS_GTHREADS=1
    -D_GLIBCXX_USE_PTHREAD_RWLOCK_T=1
    -D_GLIBCXX_USE_SCHED_YIELD=1
    -I"${root}/platform/ps3/toolchain"
    -isystem "${pthread_prefix}/include"
    -isystem "${PSL1GHT}/ppu/include"
    -isystem "${PS3DEV}/ppu/powerpc64-ps3-elf/include/c++/13.2.0/bits"
)
for source_record in "${gcc_sources[@]}"; do
    IFS='|' read -r source_name _ _ <<< "${source_record}"
    source_object="${supplement_build}/${source_name%.cc}.o"
    "${ppu_cxx}" "${gthread_flags[@]}" -c \
        "${gcc_source}/${source_name}" -o "${source_object}"
    supplement_objects+=("${source_object}")
done
cmake -E rm -f "${supplement}"
"${ppu_ar}" rcs "${supplement}" "${supplement_objects[@]}"
"${ppu_ranlib}" "${supplement}"

# ICU 70 is a C++11 consumer while OpenMW is a C++20 consumer. Compile the
# same adapter through both language modes so either surface fails closed.
"${ppu_cxx}" "${gthread_flags[@]}" -std=gnu++11 -Wall -Wextra -Wpedantic \
    -Werror -c "${root}/platform/ps3/deps/GthreadCxx11Compile.cpp" \
    -o "${supplement_build}/gthread-cxx11-compile.o"

cmake -S "${root}" -B "${host_build}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_GTHREAD_PROBE=ON
cmake --build "${host_build}" --target openmw_ps3_gthread_probe --parallel
ctest --test-dir "${host_build}" --output-on-failure -R '^gthread_contract$'

cmake -S "${root}" -B "${ppu_build}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_GTHREAD_PROBE=ON \
    -DOPENMW_PS3_GTHREAD_INCLUDE_DIR="${root}/platform/ps3/toolchain" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY="${supplement}" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a"
cmake --build "${ppu_build}" --target openmw_ps3_gthread_probe --parallel

host_probe="${host_build}/platform/ps3/deps/openmw_ps3_gthread_probe"
ppu_probe="${ppu_build}/platform/ps3/deps/openmw_ps3_gthread_probe.elf"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" | tee "${host_build}/openmw_ps3_gthread_probe.txt"
grep -Fq "passed=1" <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" \
    > "${ppu_build}/openmw_ps3_gthread_probe.size.txt"

sha256sum "${pthread_archive}" "${pthread_join_patch}" \
    "${pthread_runtime_patch}" "${pthread_early_init_patch}" \
    "${root}/platform/ps3/toolchain/bits/gthr-default.h" \
    "${root}/platform/ps3/deps/GthreadCxx11Compile.cpp" \
    "${pthread_prefix}/lib/libpthread.a" "${supplement}" \
    "${host_probe}" "${ppu_probe}"
