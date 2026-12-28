#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
export OPENMW_PS3_WP1301_OUTPUT_ROOT="${root}/artifacts/diagnostics/wp1313-exterior-heap-census-nativepack-v1"
export OPENMW_PS3_WP1301_RAW_NAME=openmw-wp1313-v1-raw.elf
export OPENMW_PS3_WP1313_SCENE_HEAP_CENSUS=1
bash "${root}/scripts/build-openmw-weighted-terrain-base-wp1301.sh" "$@"
