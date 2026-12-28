#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source="${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}"
files=("${source}/components/nifosg/particle.hpp" "${source}/components/nifosg/particle.cpp")
hashes=(2eeb191d88119271b78992eb3a0c06bef126a1c201c7f6028ba9741bcf8b1ee2
        8fe31ca6218dbb30c7e9191c6cd1e6b7dbfe3cc12548632e83b728f3ae80c64b)
for i in "${!files[@]}"; do
    [[ "$(sha256sum "${files[i]}" | cut -d' ' -f1)" == "${hashes[i]}" ]] || {
        printf 'WP1316 original particle input drifted: %s\n' "${files[i]}" >&2
        exit 1
    }
done
export OPENMW_PS3_WP1315_OUTPUT_ROOT="${OPENMW_PS3_WP1316_OUTPUT_ROOT:-${root}/artifacts/diagnostics/wp1316-native-particles-nativepack-v1}"
export OPENMW_PS3_WP1315_RAW_NAME="${OPENMW_PS3_WP1316_RAW_NAME:-openmw-wp1316-v1-raw.elf}"
[[ ! -e "${OPENMW_PS3_WP1315_OUTPUT_ROOT}" ]]
backup_parent="${OPENMW_PS3_BUILD_BACKUP_ROOT:-${HOME}/.cache/openmw-ps3/build-backups}"
mkdir -p "${backup_parent}"
backup="$(mktemp -d "${backup_parent}/openmw-wp1316-particles.XXXXXX")"
for i in "${!files[@]}"; do cp -p "${files[i]}" "${backup}/${i}"; done
restore() {
    local status=$? i
    for i in "${!files[@]}"; do
        cp -p "${backup}/${i}" "${files[i]}" || status=1
        [[ "$(sha256sum "${files[i]}" | cut -d' ' -f1)" == "${hashes[i]}" ]] || status=1
    done
    if [[ "${status}" == 0 ]]; then
        sha256sum "${files[@]}" > "${OPENMW_PS3_WP1315_OUTPUT_ROOT}/PARTICLE-SOURCE-RESTORATION-SHA256SUMS"
        rm -rf -- "${backup}"
        printf 'WP1316_PARTICLE_RESTORATION_PASS files=2\n'
    else
        printf 'WP1316 original backup retained: %s\n' "${backup}" >&2
    fi
    exit "${status}"
}
trap restore EXIT
patch="${root}/overlays/openmw-0.51.0/wp1316-ps3-native-particle-provider.patch"
git -C "${source}" apply --check --recount "${patch}"
git -C "${source}" apply --recount "${patch}"
# The base-class layout changes. Rebuild all consumers through Ninja's dependency
# graph; a particle.cpp-only relink would leave incompatible engine objects.
bash "${root}/scripts/build-openmw-transparent-traversal-wp1315.sh" "$@"
sha256sum "${files[@]}" > "${OPENMW_PS3_WP1315_OUTPUT_ROOT}/PARTICLE-BUILD-SHA256SUMS"
