#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="${OPENMW_PS3_PREGAME_BUILD_DIR:-${root}/build/wp350-pregame-ppu}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"

automation=OFF
if [[ "${OPENMW_PS3_PREGAME_AUTOMATION:-0}" == "1" ]]; then
    automation=ON
fi

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

cmake -S "${root}" -B "${build_dir}" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_PREGAME_PROBE=ON \
    -DOPENMW_PS3_PREGAME_AUTOMATION="${automation}"
cmake --build "${build_dir}" --target openmw_ps3_pregame_probe --parallel

elf="${build_dir}/platform/ps3/frontend/openmw_ps3_pregame_probe.elf"
"${PS3DEV}/ppu/bin/ppu-size" "${elf}" \
    > "${build_dir}/openmw_ps3_pregame_probe.size.txt"
sha256sum "${elf}"
