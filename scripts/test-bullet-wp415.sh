#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
version="3.17"
archive="${root}/vendor-cache/bullet-${version}.tar.gz"
source_url="https://github.com/bulletphysics/bullet3/archive/refs/tags/${version}.tar.gz"
archive_bytes="131995187"
archive_sha256="baa642c906576d4d98d041d0acb80d85dd6eff6e3c16a009b1abf1ccd2bc0a61"
archive_sha512="a5105bf5f1dd365a64a350755c7d2c97942f74897a18dcdb3651e6732fd55cc1030a096f5808cf50575281f05e3ac09aa50a48d271a47b94cd61f5167a72b7cc"
expected_semantic_hash="e0243f1ad22b6c7e"
work_root="${OPENMW_PS3_BULLET_WORK_ROOT:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp415-bullet-${version}}"
source_root="${work_root}/source"
source_dir="${source_root}/bullet3-${version}"
host_build="${work_root}/build-host"
ppu_build="${work_root}/build-ppu"
host_contract_build="${work_root}/contract-host"
ppu_contract_build="${work_root}/contract-ppu"
gthread_work_root="${OPENMW_PS3_GTHREAD_WORK_ROOT:-${work_root}/gthread}"
pthread_prefix="${OPENMW_PS3_BULLET_PTHREAD_PREFIX:-${gthread_work_root}/pthread-prefix}"
gthread_library="${OPENMW_PS3_BULLET_GTHREAD_LIBRARY:-${gthread_work_root}/supplement/libopenmw_ps3_gthread.a}"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/ppu/bin:${PS3DEV}/bin:${PATH}"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

if [[ "${work_root}" == *' '* ]]; then
    printf 'WP-415 work root must not contain spaces: %s\n' "${work_root}" >&2
    exit 2
fi

mkdir -p "${root}/vendor-cache" "${work_root}"
if [[ ! -f "${archive}" ]]; then
    curl --fail --location --output "${archive}" "${source_url}"
fi
[[ "$(stat --format='%s' "${archive}")" == "${archive_bytes}" ]] || {
    printf 'Unexpected Bullet archive size: %s\n' "${archive}" >&2
    exit 1
}
printf '%s  %s\n' "${archive_sha256}" "${archive}" \
    | sha256sum --check --status
printf '%s  %s\n' "${archive_sha512}" "${archive}" \
    | sha512sum --check --status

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
    "${pthread_prefix}/include/semaphore.h" \
    "${pthread_prefix}/lib/libpthread.a" \
    "${gthread_library}"; do
    [[ -s "${required}" ]] || {
        printf 'Missing WP-395 thread prerequisite: %s\n' "${required}" >&2
        exit 1
    }
done

if [[ ! -f "${source_dir}/CMakeLists.txt" ]]; then
    mkdir -p "${source_root}"
    cmake -E chdir "${source_root}" cmake -E tar xf "${archive}"
fi
grep -Fq 'licensed under the zlib license' "${source_dir}/LICENSE.txt"

repo_alias="${work_root}/repo"
if [[ -L "${repo_alias}" ]]; then
    [[ "$(realpath "${repo_alias}")" == "${root}" ]] || {
        printf 'WP-415 repository alias points elsewhere: %s\n' "${repo_alias}" >&2
        exit 2
    }
elif [[ -e "${repo_alias}" ]]; then
    printf 'Refusing non-symlink repository alias: %s\n' "${repo_alias}" >&2
    exit 2
else
    ln -s "${root}" "${repo_alias}"
fi

common_cmake=(
    -G Ninja
    -DCMAKE_BUILD_TYPE=Release
    -DBUILD_SHARED_LIBS=OFF
    -DUSE_DOUBLE_PRECISION=ON
    -DBULLET2_MULTITHREADING=ON
    -DBULLET2_USE_OPEN_MP_MULTITHREADING=OFF
    -DBULLET2_USE_TBB_MULTITHREADING=OFF
    -DBUILD_BULLET3=OFF
    -DBUILD_PYBULLET=OFF
    -DBUILD_BULLET2_DEMOS=OFF
    -DBUILD_CPU_DEMOS=OFF
    -DBUILD_OPENGL3_DEMOS=OFF
    -DBUILD_EXTRAS=OFF
    -DBUILD_UNIT_TESTS=OFF
    -DBUILD_ENET=OFF
    -DBUILD_CLSOCKET=OFF
    -DBUILD_EGL=OFF
    -DUSE_GRAPHICAL_BENCHMARK=OFF
    -DINSTALL_LIBS=OFF
    '-DCMAKE_CXX_FLAGS_RELEASE=-O2 -DNDEBUG -std=gnu++20'
)

cmake -S "${source_dir}" -B "${host_build}" \
    "${common_cmake[@]}" \
    '-DCMAKE_C_FLAGS=-O2 -ffunction-sections -fdata-sections' \
    '-DCMAKE_CXX_FLAGS=-ffunction-sections -fdata-sections'
cmake --build "${host_build}" --target BulletCollision LinearMath \
    --parallel "${jobs}"

target_cxx_flags="-mcpu=cell -mhard-float -ffunction-sections -fdata-sections -D__PSL1GHT__=1 -DINCLUDE_NP=1 -I${repo_alias}/platform/ps3/compat/include -I${repo_alias}/platform/ps3/toolchain -isystem ${pthread_prefix}/include -isystem ${PSL1GHT}/ppu/include"
cmake -S "${source_dir}" -B "${ppu_build}" \
    "${common_cmake[@]}" \
    -DCMAKE_TOOLCHAIN_FILE="${repo_alias}/cmake/ps3/PS3Toolchain.cmake" \
    '-DCMAKE_C_FLAGS=-O2 -mcpu=cell -mhard-float -ffunction-sections -fdata-sections -D__PSL1GHT__=1 -DINCLUDE_NP=1' \
    -DCMAKE_CXX_FLAGS="${target_cxx_flags}" \
    '-DCMAKE_EXE_LINKER_FLAGS=-Wl,--gc-sections'
cmake --build "${ppu_build}" --target BulletCollision LinearMath \
    --parallel "${jobs}"

for build in "${host_build}" "${ppu_build}"; do
    grep -Fq 'USE_DOUBLE_PRECISION:BOOL=ON' "${build}/CMakeCache.txt"
    grep -Fq 'BULLET2_MULTITHREADING:BOOL=ON' "${build}/CMakeCache.txt"
    grep -Fq -- '-DBT_USE_DOUBLE_PRECISION' "${build}/build.ninja"
    grep -Fq -- '-DBT_THREADSAFE=1' "${build}/build.ninja"
    grep -Fq -- '-std=gnu++20' "${build}/build.ninja"
    ! grep -Eq -- '-DBT_USE_(OPENMP|TBB)' "${build}/build.ninja"
done

host_collision="${host_build}/src/BulletCollision/libBulletCollision.a"
host_linear="${host_build}/src/LinearMath/libLinearMath.a"
ppu_collision="${ppu_build}/src/BulletCollision/libBulletCollision.a"
ppu_linear="${ppu_build}/src/LinearMath/libLinearMath.a"
for archive_path in \
    "${host_collision}" "${host_linear}" \
    "${ppu_collision}" "${ppu_linear}"; do
    [[ -s "${archive_path}" ]] || {
        printf 'Missing Bullet static archive: %s\n' "${archive_path}" >&2
        exit 1
    }
done

cmake -S "${repo_alias}" -B "${host_contract_build}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_BULLET_PROBE=ON \
    -DOPENMW_PS3_BULLET_INCLUDE_DIR="${source_dir}/src" \
    -DOPENMW_PS3_BULLET_COLLISION_LIBRARY="${host_collision}" \
    -DOPENMW_PS3_BULLET_LINEAR_MATH_LIBRARY="${host_linear}"
cmake --build "${host_contract_build}" --target openmw_ps3_bullet_probe \
    --parallel "${jobs}"
ctest --test-dir "${host_contract_build}" --output-on-failure \
    -R '^bullet_contract$'

cmake -S "${repo_alias}" -B "${ppu_contract_build}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${repo_alias}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_BULLET_PROBE=ON \
    -DOPENMW_PS3_BULLET_INCLUDE_DIR="${source_dir}/src" \
    -DOPENMW_PS3_BULLET_COLLISION_LIBRARY="${ppu_collision}" \
    -DOPENMW_PS3_BULLET_LINEAR_MATH_LIBRARY="${ppu_linear}" \
    -DOPENMW_PS3_GTHREAD_INCLUDE_DIR="${repo_alias}/platform/ps3/toolchain" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY="${gthread_library}" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a"
cmake --build "${ppu_contract_build}" --target openmw_ps3_bullet_probe \
    --parallel "${jobs}"

host_probe="${host_contract_build}/platform/ps3/deps/openmw_ps3_bullet_probe"
ppu_probe="${ppu_contract_build}/platform/ps3/deps/openmw_ps3_bullet_probe.elf"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" \
    | tee "${host_contract_build}/openmw_ps3_bullet_probe.txt"
grep -Fq 'bullet_result passed=1 version=1 double=1 threadsafe=1' \
    <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"

size_file="${ppu_contract_build}/openmw_ps3_bullet_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" | tee "${size_file}"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${size_file}")"
ppu_total="$(awk 'NR == 2 { print $4 }' "${size_file}")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 524288 ]] || {
    printf 'WP-415 PPU BSS exceeds 512 KiB: %s\n' "${ppu_bss}" >&2
    exit 1
}
[[ "${ppu_total}" =~ ^[0-9]+$ && "${ppu_total}" -lt 1572864 ]] || {
    printf 'WP-415 linked PPU contract exceeds 1.5 MiB: %s\n' "${ppu_total}" >&2
    exit 1
}

OPENMW_PS3_BULLET_BUILD_DIR="${ppu_contract_build}" \
    bash "${root}/scripts/package-bullet-probe.sh"

sha256sum \
    "${archive}" \
    "${root}/platform/ps3/compat/include/memory.h" \
    "${host_collision}" "${host_linear}" \
    "${ppu_collision}" "${ppu_linear}" \
    "${host_probe}" "${ppu_probe}" \
    | tee "${work_root}/wp415-sha256.txt"

printf '%s\n' \
    'WP-415 Bullet contract passed:' \
    "  source: Bullet ${version}, OpenMW-pinned archive identity" \
    '  profile: BulletCollision + LinearMath, double precision, thread-safe' \
    "  host semantic hash: ${expected_semantic_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  PPU total: ${ppu_total} bytes" \
    "  RPCS3-ready stage: ${root}/build/wp415-contract-rpcs3"
