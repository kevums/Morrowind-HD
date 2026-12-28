#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source="${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}"
files=("${source}/components/esm3/infoorder.hpp" "${source}/apps/openmw/mwscript/dialogueextensions.cpp")
before="$(sha256sum "${files[@]}")"
audit_restore() {
    local status=$?
    if [[ "$(sha256sum "${files[@]}")" != "${before}" ]]; then
        printf 'WP1296 dialogue source restoration failed\n' >&2
        status=1
    fi
    exit "${status}"
}
trap audit_restore EXIT
export OPENMW_PS3_WP1294_OUTPUT_ROOT="${root}/artifacts/diagnostics/wp1296-dialogue-handoff-production-nativepack-v1"
export OPENMW_PS3_WP1294_RAW_NAME="openmw-wp1296-production-v1-raw.elf"
export OPENMW_PS3_WP1266_PRODUCTION_EXTRA3_PATCH="${root}/overlays/openmw-0.51.0/wp1296-ps3-dialogue-info-handoff.patch"
bash "${root}/scripts/build-openmw-direct-vbo-scan-production-wp1294.sh" "$@"
printf '%s\n' "${before}" > "${OPENMW_PS3_WP1294_OUTPUT_ROOT}/DIALOGUE-SOURCE-RESTORATION-SHA256SUMS"
