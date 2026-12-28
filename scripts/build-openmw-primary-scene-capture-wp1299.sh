#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
export OPENMW_PS3_WP1298_OUTPUT_ROOT="${root}/artifacts/diagnostics/wp1299-primary-scene-capture-nativepack-v1"
export OPENMW_PS3_WP1298_RAW_NAME="openmw-wp1299-v1-raw.elf"
bash "${root}/scripts/build-openmw-nearby-render-census-wp1298.sh" "$@"
