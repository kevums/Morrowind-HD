#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
export OPENMW_PS3_WP1315_OUTPUT_ROOT="${OPENMW_PS3_WP1316_OUTPUT_ROOT:-${root}/artifacts/diagnostics/wp1316-native-particles-nativepack-v1}"
export OPENMW_PS3_WP1315_RAW_NAME="${OPENMW_PS3_WP1316_RAW_NAME:-openmw-wp1316-v1-raw.elf}"
python3 "${root}/tools/verify_restoration_manifest_wp1316.py" \
    --manifest "${OPENMW_PS3_WP1316_RESTORATION_MANIFEST:-${root}/reports/renderer/wp1316-restoration-expected-v2.json}" \
    --output "${OPENMW_PS3_WP1315_OUTPUT_ROOT}/FULL-RESTORATION-RECHECK.json"
sha256sum -c "${OPENMW_PS3_WP1315_OUTPUT_ROOT}/PARTICLE-SOURCE-RESTORATION-SHA256SUMS"
bash "${root}/scripts/finalize-transparent-traversal-wp1315.sh" "$@"
