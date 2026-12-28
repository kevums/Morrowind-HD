#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source_root="${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}"
material="${source_root}/components/terrain/material.cpp"
expected=92e0c54acb2b1c48ee38109b6301b9372d30c957a32641ff1f607b745c371efa
[[ "$(sha256sum "${material}" | cut -d' ' -f1)" == "${expected}" ]] || {
    printf 'WP1301 terrain material source drifted\n' >&2
    exit 1
}
# Keep recovery inputs across WSL restarts; /tmp is cleared at boot.
backup_parent="${OPENMW_PS3_BUILD_BACKUP_ROOT:-${HOME}/.cache/openmw-ps3/build-backups}"
mkdir -p "${backup_parent}"
backup="$(mktemp "${backup_parent}/openmw-wp1301-material.XXXXXX")"
cp -p "${material}" "${backup}"
restore_material() {
    local status=$?
    cp -p "${backup}" "${material}" || status=1
    if [[ "$(sha256sum "${material}" | cut -d' ' -f1)" != "${expected}" ]]; then
        printf 'WP1301 material restoration failed\n' >&2
        status=1
    else
        rm -f "${backup}"
    fi
    exit "${status}"
}
trap restore_material EXIT
patch="${root}/overlays/openmw-0.51.0/wp1301-ps3-weighted-terrain-base.patch"
git -C "${source_root}" apply --check --recount "${patch}"
git -C "${source_root}" apply --recount "${patch}"
export OPENMW_PS3_WP1300_OUTPUT_ROOT="${OPENMW_PS3_WP1301_OUTPUT_ROOT:-${root}/artifacts/diagnostics/wp1301-weighted-terrain-base-nativepack-v1}"
export OPENMW_PS3_WP1300_RAW_NAME="${OPENMW_PS3_WP1301_RAW_NAME:-openmw-wp1301-v1-raw.elf}"
bash "${root}/scripts/build-openmw-terrain-global-depth-routing-wp1300.sh" "$@"
printf '%s  %s\n' "${expected}" "${material}" > \
    "${OPENMW_PS3_WP1300_OUTPUT_ROOT}/TERRAIN-SOURCE-RESTORATION-SHA256SUMS"
