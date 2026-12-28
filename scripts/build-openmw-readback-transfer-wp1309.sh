#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
g++ -std=c++20 -O2 -Wall -Wextra -Werror -I"${root}/tests/renderer/rsx_transfer_stubs" \
    -I"${root}" "${root}/tests/renderer/test_readback_transfer.cpp" -o /tmp/openmw-wp1309-readback-transfer
/tmp/openmw-wp1309-readback-transfer
export OPENMW_PS3_WP1301_OUTPUT_ROOT="${root}/artifacts/diagnostics/wp1309-readback-transfer-nativepack-v2"
export OPENMW_PS3_WP1301_RAW_NAME=openmw-wp1309-v2-raw.elf
bash "${root}/scripts/build-openmw-weighted-terrain-base-wp1301.sh" "$@"
