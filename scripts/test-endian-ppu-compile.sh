#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="${OPENMW_PS3_ENDIAN_PPU_BUILD_DIR:-${repo_root}/build/wp020-ppu}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"

python3 "${repo_root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${repo_root}/config/toolchain-lock.json"

mkdir -p "${build_dir}"
"${PS3DEV}/ppu/bin/ppu-g++" \
    -std=gnu++20 \
    -Wall -Wextra -Wpedantic -Werror \
    -DOPENMW_PS3_TEST_FORCED_BIG=0 \
    -I"${repo_root}" \
    -c "${repo_root}/tests/endian/test_little_endian_io.cpp" \
    -o "${build_dir}/test_little_endian_io.o"

sha256sum "${build_dir}/test_little_endian_io.o"
