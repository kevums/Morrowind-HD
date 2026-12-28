#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
revision="03259f3287ff8330f0d66fcd98d022edddffaa97"
archive="${root}/vendor-cache/recastnavigation-${revision}.zip"
source_root="${root}/build/wp360-recast-src"
source_dir="${source_root}/recastnavigation-${revision}"
host_build="${root}/build/wp360-recast-host"
ppu_build="${root}/build/wp360-recast-ppu"
host_prefix="${root}/build/wp360-host-prefix"
ppu_prefix="${root}/build/wp360-ps3-prefix"
host_contract="${root}/build/wp360-contract-host"
ppu_contract="${root}/build/wp360-contract-ppu"
expected_sha512="63db2ac90904764d7f1466d3c95994ec51d777cddd870b70f8ef674c09ed166b3d16ffc4ac1d18d0eab865fda4bf51b6ea17049025b66a338d3cadd0f48dc712"
source_url="https://github.com/OpenMW/recastnavigation/archive/${revision}.zip"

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

if [[ ! -f "${source_dir}/CMakeLists.txt" ]]; then
    mkdir -p "${source_root}"
    cmake -E chdir "${source_root}" cmake -E tar xf "${archive}"
fi

common_options=(
    -G Ninja
    -DCMAKE_BUILD_TYPE=Release
    -DBUILD_SHARED_LIBS=OFF
    -DRECASTNAVIGATION_DEMO=OFF
    -DRECASTNAVIGATION_TESTS=OFF
    -DRECASTNAVIGATION_EXAMPLES=OFF
)

cmake -S "${source_dir}" -B "${host_build}" \
    "${common_options[@]}" \
    -DCMAKE_INSTALL_PREFIX="${host_prefix}"
cmake --build "${host_build}" --target install --parallel

cmake -S "${source_dir}" -B "${ppu_build}" \
    "${common_options[@]}" \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DCMAKE_C_FLAGS_RELEASE="-O3 -DNDEBUG -mminimal-toc" \
    -DCMAKE_CXX_FLAGS_RELEASE="-O3 -DNDEBUG -mminimal-toc" \
    -DCMAKE_INSTALL_PREFIX="${ppu_prefix}"
cmake --build "${ppu_build}" --target install --parallel

cmake -S "${root}" -B "${host_contract}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DOPENMW_PS3_BUILD_RECAST_PROBE=ON \
    -DRecastNavigation_DIR="${host_prefix}/lib/cmake/recastnavigation"
cmake --build "${host_contract}" --target openmw_ps3_recast_probe --parallel
ctest --test-dir "${host_contract}" --output-on-failure -R '^recast_contract$'

cmake -S "${root}" -B "${ppu_contract}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_RECAST_PROBE=ON \
    -DRecastNavigation_DIR="${ppu_prefix}/lib/cmake/recastnavigation"
cmake --build "${ppu_contract}" --target openmw_ps3_recast_probe --parallel

host_probe="${host_contract}/platform/ps3/deps/openmw_ps3_recast_probe"
ppu_probe="${ppu_contract}/platform/ps3/deps/openmw_ps3_recast_probe.elf"
"${host_probe}"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" \
    > "${ppu_contract}/openmw_ps3_recast_probe.size.txt"
sha256sum "${archive}" "${host_probe}" "${ppu_probe}"
