#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
revision="1.9.4"
archive="${root}/vendor-cache/lz4-v${revision}.tar.gz"
source_root="${root}/build/wp370-lz4-src"
source_dir="${source_root}/lz4-${revision}"
host_build="${root}/build/wp370-lz4-host"
ppu_build="${root}/build/wp370-lz4-ppu"
host_prefix="${root}/build/wp370-host-prefix"
ppu_prefix="${root}/build/wp370-ps3-prefix"
host_contract="${root}/build/wp370-contract-host"
ppu_contract="${root}/build/wp370-contract-ppu"
expected_sha512="043a9acb2417624019d73db140d83b80f1d7c43a6fd5be839193d68df8fd0b3f610d7ed4d628c2a9184f7cde9a0fd1ba9d075d8251298e3eb4b3a77f52736684"
source_url="https://github.com/lz4/lz4/archive/refs/tags/v${revision}.tar.gz"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

mkdir -p "${root}/vendor-cache"
if [[ ! -f "${archive}" ]]; then
    curl --fail --location --output "${archive}" "${source_url}"
fi
printf '%s  %s\n' "${expected_sha512}" "${archive}" | sha512sum --check --status

if [[ ! -f "${source_dir}/build/cmake/CMakeLists.txt" ]]; then
    mkdir -p "${source_root}"
    cmake -E chdir "${source_root}" cmake -E tar xf "${archive}"
fi

common_options=(
    -G Ninja
    -DCMAKE_BUILD_TYPE=Release
    -DBUILD_SHARED_LIBS=OFF
    -DBUILD_STATIC_LIBS=ON
    -DLZ4_BUILD_CLI=OFF
    -DLZ4_BUILD_LEGACY_LZ4C=OFF
    -DLZ4_POSITION_INDEPENDENT_LIB=OFF
)

cmake -S "${source_dir}/build/cmake" -B "${host_build}" \
    "${common_options[@]}" \
    -DCMAKE_INSTALL_PREFIX="${host_prefix}"
cmake --build "${host_build}" --target install --parallel

cmake -S "${source_dir}/build/cmake" -B "${ppu_build}" \
    "${common_options[@]}" \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DCMAKE_INSTALL_PREFIX="${ppu_prefix}"
cmake --build "${ppu_build}" --target install --parallel

cmake -S "${root}" -B "${host_contract}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DOPENMW_PS3_BUILD_LZ4_PROBE=ON \
    -Dlz4_DIR="${host_prefix}/lib/cmake/lz4"
cmake --build "${host_contract}" --target openmw_ps3_lz4_probe --parallel
ctest --test-dir "${host_contract}" --output-on-failure -R '^lz4_contract$'

cmake -S "${root}" -B "${ppu_contract}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_LZ4_PROBE=ON \
    -Dlz4_DIR="${ppu_prefix}/lib/cmake/lz4"
cmake --build "${ppu_contract}" --target openmw_ps3_lz4_probe --parallel

host_probe="${host_contract}/platform/ps3/deps/openmw_ps3_lz4_probe"
ppu_probe="${ppu_contract}/platform/ps3/deps/openmw_ps3_lz4_probe.elf"
"${host_probe}"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" \
    > "${ppu_contract}/openmw_ps3_lz4_probe.size.txt"
sha256sum "${archive}" "${host_probe}" "${ppu_probe}"
