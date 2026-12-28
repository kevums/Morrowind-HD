#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
release_dir="${OPENMW_PS3_WP320_RELEASE_DIR:-${root}/build/wp320-release}"
sanitize_dir="${OPENMW_PS3_WP320_SANITIZE_DIR:-${root}/build/wp320-sanitize}"
ppu_dir="${OPENMW_PS3_WP320_PPU_DIR:-${root}/build/wp320-ppu}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"

cmake -S "${root}" -B "${release_dir}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Release
cmake --build "${release_dir}" --parallel
ctest --test-dir "${release_dir}" --output-on-failure

cmake -S "${root}" -B "${sanitize_dir}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Debug \
    -DCMAKE_C_FLAGS="-fsanitize=address,undefined -fno-omit-frame-pointer" \
    -DCMAKE_CXX_FLAGS="-fsanitize=address,undefined -fno-omit-frame-pointer" \
    -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address,undefined"
cmake --build "${sanitize_dir}" --parallel
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1 \
    ctest --test-dir "${sanitize_dir}" --output-on-failure

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"
cmake -S "${root}" -B "${ppu_dir}" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_MOVE_PROBE=ON \
    -DOPENMW_PS3_BUILD_PREGAME_PROBE=ON \
    -DOPENMW_PS3_PREGAME_AUTOMATION=OFF
cmake --build "${ppu_dir}" --target \
    openmw_ps3_cxx20_probe openmw_ps3_move_probe \
    openmw_ps3_pregame_probe --parallel

"${PS3DEV}/ppu/bin/ppu-size" \
    "${ppu_dir}/platform/ps3/probe/openmw_ps3_cxx20_probe.elf" \
    "${ppu_dir}/platform/ps3/input/openmw_ps3_move_probe.elf" \
    "${ppu_dir}/platform/ps3/frontend/openmw_ps3_pregame_probe.elf"

printf 'PS3 input verification complete: release, ASan/UBSan, PPU\n'
