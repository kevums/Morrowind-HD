#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source_root="${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}"
updater="${source_root}/components/sceneutil/stateupdater.cpp"
expected=0c4e1623c3fd207a726cfde8b715a72344aaa5ad4796ff917141b24a47415aee
[[ "$(sha256sum "${updater}" | cut -d' ' -f1)" == "${expected}" ]] || {
    printf 'WP1300 view updater source drifted\n' >&2
    exit 1
}
# Keep recovery inputs across WSL restarts; /tmp is cleared at boot.
backup_parent="${OPENMW_PS3_BUILD_BACKUP_ROOT:-${HOME}/.cache/openmw-ps3/build-backups}"
mkdir -p "${backup_parent}"
backup="$(mktemp "${backup_parent}/openmw-wp1300-updater.XXXXXX")"
cp -p "${updater}" "${backup}"
restore_updater() {
    local status=$?
    cp -p "${backup}" "${updater}" || status=1
    if [[ "$(sha256sum "${updater}" | cut -d' ' -f1)" != "${expected}" ]]; then
        printf 'WP1300 updater restoration failed\n' >&2
        status=1
    else
        rm -f "${backup}"
    fi
    exit "${status}"
}
trap restore_updater EXIT
patch="${root}/overlays/openmw-0.51.0/wp1300-ps3-publish-view-depth-unit.patch"
git -C "${source_root}" apply --check --recount "${patch}"
git -C "${source_root}" apply --recount "${patch}"
export OPENMW_PS3_WP1298_OUTPUT_ROOT="${OPENMW_PS3_WP1300_OUTPUT_ROOT:-${root}/artifacts/diagnostics/wp1300-terrain-global-depth-routing-nativepack-v1}"
export OPENMW_PS3_WP1298_RAW_NAME="${OPENMW_PS3_WP1300_RAW_NAME:-openmw-wp1300-v1-raw.elf}"
bash "${root}/scripts/build-openmw-nearby-render-census-wp1298.sh" "$@"
printf '%s  %s\n' "${expected}" "${updater}" > \
    "${OPENMW_PS3_WP1298_OUTPUT_ROOT}/UPDATER-SOURCE-RESTORATION-SHA256SUMS"
