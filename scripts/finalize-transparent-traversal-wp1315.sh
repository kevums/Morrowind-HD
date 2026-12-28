#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
export OPENMW_PS3_WP1314_OUTPUT_ROOT="${OPENMW_PS3_WP1315_OUTPUT_ROOT:-${root}/artifacts/diagnostics/wp1315-transparent-traversal-nativepack-v1}"
export OPENMW_PS3_WP1314_RAW_NAME="${OPENMW_PS3_WP1315_RAW_NAME:-openmw-wp1315-v1-raw.elf}"
sha256sum -c "${OPENMW_PS3_WP1314_OUTPUT_ROOT}/TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS"
bash "${root}/scripts/finalize-live-resource-cache-wp1314.sh" "$@"
