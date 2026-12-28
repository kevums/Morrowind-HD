#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source="${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}"
cache="${source}/components/resource/objectcache.hpp"
scene="${source}/apps/openmw/mwworld/scene.cpp"
sdl=/home/kevums/.cache/openmw-ps3/wp1054-sdl2-canonical-name-v2/prefix-ppu/lib/libSDL2.a
candidate_sdl="${root}/artifacts/diagnostics/wp1312-connection-id-ppu-v1/libSDL2.a"
files=("${cache}" "${scene}" "${sdl}")
hashes=(19d06ae59a0ffc4d24181820c22cae61ff734abb707b57f4321cc4ff6d1fdfbf
        c8c5fefe9b59bd8e2caabca0a7734848a43d09f8138d2b4495f26a1870380185
        03775cd2b1e5524d92386353895ed75905e71f9a27169e43dedbb5eb9bc78de7)
for i in "${!files[@]}"; do
    [[ "$(sha256sum "${files[i]}" | cut -d' ' -f1)" == "${hashes[i]}" ]] || {
        printf 'WP1314 original input drifted: %s\n' "${files[i]}" >&2
        exit 1
    }
done
[[ "$(sha256sum "${candidate_sdl}" | cut -d' ' -f1)" == 7f5b0d1b9a72ff75d7f7c61b03c49390c7d0f0f1170863c81089d8cf1016a6a4 ]]
export OPENMW_PS3_WP1301_OUTPUT_ROOT="${OPENMW_PS3_WP1314_OUTPUT_ROOT:-${root}/artifacts/diagnostics/wp1314-live-resource-cache-nativepack-v1}"
export OPENMW_PS3_WP1301_RAW_NAME="${OPENMW_PS3_WP1314_RAW_NAME:-openmw-wp1314-v1-raw.elf}"
[[ "${OPENMW_PS3_WP1301_RAW_NAME}" != */* && "${OPENMW_PS3_WP1301_RAW_NAME}" == *-raw.elf ]] || {
    printf 'Expected a raw ELF basename ending in -raw.elf\n' >&2
    exit 1
}
[[ ! -e "${OPENMW_PS3_WP1301_OUTPUT_ROOT}" ]]
unset OPENMW_PS3_WP1312_RELINK_SDL_ARCHIVE OPENMW_PS3_WP1313_SCENE_HEAP_CENSUS
# Keep recovery inputs across WSL restarts; /tmp is cleared at boot.
backup_parent="${OPENMW_PS3_BUILD_BACKUP_ROOT:-${HOME}/.cache/openmw-ps3/build-backups}"
mkdir -p "${backup_parent}"
backup="$(mktemp -d "${backup_parent}/openmw-wp1314-originals.XXXXXX")"
for i in "${!files[@]}"; do cp -p "${files[i]}" "${backup}/${i}"; done
restore() {
    local status=$? i
    for i in "${!files[@]}"; do
        cp -p "${backup}/${i}" "${files[i]}" || status=1
        [[ "$(sha256sum "${files[i]}" | cut -d' ' -f1)" == "${hashes[i]}" ]] || status=1
    done
    if [[ "${status}" == 0 ]]; then
        rm -rf -- "${backup}"
        printf 'WP1314_SOURCE_SDL_RESTORATION_PASS files=3\n'
    else
        printf 'WP1314 original backup retained: %s\n' "${backup}" >&2
    fi
    exit "${status}"
}
trap restore EXIT
for patch in wp1314-retain-live-cache-entries-at-zero-expiry.patch wp1313-ps3-exterior-heap-census.patch; do
    git -C "${source}" apply --check --recount "${root}/overlays/openmw-0.51.0/${patch}"
    git -C "${source}" apply --recount "${root}/overlays/openmw-0.51.0/${patch}"
done
cp "${candidate_sdl}" "${sdl}"
# This template header has many consumers: use Ninja's full dependency graph.
# Existing OpenMW build objects advance to the candidate, while the wrappers
# restore the authoritative executable, sources, SDK and OSG inputs.
bash "${root}/scripts/build-openmw-weighted-terrain-base-wp1301.sh" "$@"
sha256sum "${cache}" "${scene}" "${sdl}" > "${OPENMW_PS3_WP1301_OUTPUT_ROOT}/CACHE-BUILD-SHA256SUMS"
