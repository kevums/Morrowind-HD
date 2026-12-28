#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
backup_root="$(mktemp -d /tmp/openmw-wp1248-production-restore.XXXXXX)"
marker_dump="$(mktemp /tmp/openmw-wp1248-production-strings.XXXXXX)"
expected_raw_sha256="576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099"
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"

restore_parked() {
    cp -p "${backup_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
    cp -p "${backup_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
    cp -p "${backup_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
    rm -f "${marker_dump}"
    rm -rf "${backup_root}"
}
trap restore_parked EXIT

cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" "${backup_root}/inputmanagerimp.cpp"
cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" "${backup_root}/inputmanagerimp.hpp"
cp -p "${source_root}/apps/openmw/mwgui/savegamedialog.cpp" "${backup_root}/savegamedialog.cpp"
cp -p "${base_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
cp -p "${base_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
cp -p "${base_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
touch "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" \
    "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" \
    "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"

for forbidden in OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE OPENMW_PS3_WP1249_TEXTURE_PIPELINE \
    record_index_route bound_texture_profile lazy_composite composite_updaters; do
    if grep -R -Fq "${forbidden}" "${source_root}/components/nif" \
        "${source_root}/components/nifosg" "${source_root}/components/resource"; then
        printf 'Production source contains diagnostic marker: %s\n' "${forbidden}" >&2
        exit 1
    fi
done

cmake --build "${build_root}" --target openmw --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
actual_raw_sha256="$(sha256sum "${build_root}/openmw" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || {
    printf 'Production build identity mismatch: %s\n' "${actual_raw_sha256}" >&2
    exit 1
}
strings "${build_root}/openmw" > "${marker_dump}"
grep -Fq 'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' "${marker_dump}"
grep -Fq 'OPENMW_PS3_SOFTWARE_CURSOR schema=2' "${marker_dump}"
grep -Fq OPENMW_PS3_SOFTWARE_CURSOR_DRAW "${marker_dump}"
for forbidden in OPENMW_PS3_WP1183 OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE \
    OPENMW_PS3_WP1249_TEXTURE_PIPELINE prebuffer_bytes= record_index_route= \
    bound_texture_profile= lazy_composite= composite_updaters=; do
    if grep -Fq "${forbidden}" "${marker_dump}"; then
        printf 'Production image contains diagnostic marker: %s\n' "${forbidden}" >&2
        exit 1
    fi
done
printf 'WP1248_PRODUCTION_BUILD_RESTORED sha256=%s\n' "${actual_raw_sha256}"
