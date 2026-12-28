#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source="${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}"
files=("${source}/apps/openmw/mwrender/transparentpass.hpp" "${source}/apps/openmw/mwrender/transparentpass.cpp")
hashes=(57a51a1e223ae4ccb5581b192fbb7fafa8744a75e9aae746cfee98967fd3c775
        aa21ccc570cacd847efacf299422d6bf568ff6dafef1f2bd55968556538de030)
for i in "${!files[@]}"; do
    [[ "$(sha256sum "${files[i]}" | cut -d' ' -f1)" == "${hashes[i]}" ]] || {
        printf 'WP1315 original transparent input drifted: %s\n' "${files[i]}" >&2
        exit 1
    }
done
export OPENMW_PS3_WP1314_OUTPUT_ROOT="${OPENMW_PS3_WP1315_OUTPUT_ROOT:-${root}/artifacts/diagnostics/wp1315-transparent-traversal-nativepack-v1}"
export OPENMW_PS3_WP1314_RAW_NAME="${OPENMW_PS3_WP1315_RAW_NAME:-openmw-wp1315-v1-raw.elf}"
[[ ! -e "${OPENMW_PS3_WP1314_OUTPUT_ROOT}" ]]
# Keep recovery inputs across WSL restarts; /tmp is cleared at boot.
backup_parent="${OPENMW_PS3_BUILD_BACKUP_ROOT:-${HOME}/.cache/openmw-ps3/build-backups}"
mkdir -p "${backup_parent}"
backup="$(mktemp -d "${backup_parent}/openmw-wp1315-transparent.XXXXXX")"
for i in "${!files[@]}"; do cp -p "${files[i]}" "${backup}/${i}"; done
restore() {
    local status=$? i
    for i in "${!files[@]}"; do
        cp -p "${backup}/${i}" "${files[i]}" || status=1
        [[ "$(sha256sum "${files[i]}" | cut -d' ' -f1)" == "${hashes[i]}" ]] || status=1
    done
    if [[ "${status}" == 0 ]]; then
        sha256sum "${files[@]}" > "${OPENMW_PS3_WP1314_OUTPUT_ROOT}/TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS"
        rm -rf -- "${backup}"
        printf 'WP1315_TRANSPARENT_RESTORATION_PASS files=2\n'
    else
        printf 'WP1315 original backup retained: %s\n' "${backup}" >&2
    fi
    exit "${status}"
}
trap restore EXIT
patch="${root}/overlays/openmw-0.51.0/wp1315-ps3-transparent-single-traversal.patch"
git -C "${source}" apply --check --recount "${patch}"
git -C "${source}" apply --recount "${patch}"
bash "${root}/scripts/build-openmw-live-resource-cache-wp1314.sh" "$@"
sha256sum "${files[@]}" > "${OPENMW_PS3_WP1314_OUTPUT_ROOT}/TRANSPARENT-BUILD-SHA256SUMS"
