#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
output_root="${repo_root}/artifacts/diagnostics/wp1248-current-production-hardware-nativepack-v1"
backup_root="$(mktemp -d /tmp/openmw-wp1248-parked.XXXXXX)"
marker_dump=""
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"

restore_parked() {
    cp -p "${backup_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
    cp -p "${backup_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
    cp -p "${backup_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
    touch "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" \
        "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" \
        "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
    [[ -z "${marker_dump}" ]] || rm -f "${marker_dump}"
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

for marker in \
    prebufferSmallPs3Nif \
    OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE; do
    grep -R -Fq "${marker}" \
        "${source_root}/components/nif/niffile.cpp" \
        "${source_root}/components/nifosg/nifloader.cpp"
done
grep -Fq 'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    "${source_root}/apps/openmw/mwgui/windowmanagerimp.cpp"
grep -Fq OPENMW_PS3_SOFTWARE_CURSOR_DRAW \
    "${repo_root}/platform/ps3/rsx/RsxNativeWorldBackend.cpp"
for forbidden in \
    OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE \
    prebuffer_bytes \
    record_index_route \
    bound_texture_profile \
    lazy_composite \
    composite_updaters \
    loader_us \
    node_setup_us \
    node_metadata_us \
    OPENMW_PS3_WP1238_TEXTURE_PROPERTY_PHASE; do
    if grep -R -Fq "${forbidden}" \
        "${source_root}/components/nif" \
        "${source_root}/components/nifosg" \
        "${source_root}/components/resource"; then
        printf 'WP1248 source contains temporary diagnostic: %s\n' "${forbidden}" >&2
        exit 1
    fi
done
[[ ! -e "${output_root}" ]] || {
    printf 'WP1248 output already exists: %s\n' "${output_root}" >&2
    exit 1
}

cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime \
    --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw \
    --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1248-v1-raw.elf"

marker_dump="$(mktemp /tmp/openmw-wp1248-strings.XXXXXX)"
strings "${output_root}/openmw-wp1248-v1-raw.elf" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    OPENMW_PS3_SOFTWARE_CURSOR_SUBMIT \
    OPENMW_PS3_SOFTWARE_CURSOR_DRAW \
    OPENMW_PS3_NATIVE_DISPLAY_SETTINGS_SAVE \
    OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK; do
    grep -Fq "${marker}" "${marker_dump}" || {
        printf 'WP1248 production marker missing: %s\n' "${marker}" >&2
        exit 1
    }
done
for forbidden in \
    OPENMW_PS3_WP1183 \
    OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE \
    prebuffer_bytes= \
    record_index_route= \
    bound_texture_profile= \
    lazy_composite= \
    composite_updaters= \
    loader_us= \
    node_setup_us= \
    node_metadata_us= \
    OPENMW_PS3_WP1238_TEXTURE_PROPERTY_PHASE; do
    if grep -Fq "${forbidden}" "${marker_dump}"; then
        printf 'WP1248 image contains temporary diagnostic: %s\n' "${forbidden}" >&2
        exit 1
    fi
done
sha256sum "${output_root}/openmw-wp1248-v1-raw.elf"
