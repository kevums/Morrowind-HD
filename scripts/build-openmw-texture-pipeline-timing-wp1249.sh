#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
output_root="${repo_root}/artifacts/diagnostics/wp1249-texture-pipeline-timing-nativepack-v1"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
backup_root="$(mktemp -d /tmp/openmw-wp1249-parked.XXXXXX)"
wp1228_applied=0
wp1231_timing_applied=0
wp1249_applied=0
marker_dump=""
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"

restore_build_source() {
    if [[ "${wp1249_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1249-ps3-texture-pipeline-timing.patch"
    fi
    if [[ "${wp1231_timing_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1231-ps3-small-nif-prebuffer-timing.patch"
    fi
    if [[ "${wp1228_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1228-ps3-image-load-phase-timing.patch"
    fi
    [[ -z "${marker_dump}" ]] || rm -f "${marker_dump}"
    cp -p "${backup_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
    cp -p "${backup_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
    cp -p "${backup_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
    rm -rf "${backup_root}"
}
trap restore_build_source EXIT

cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" "${backup_root}/inputmanagerimp.cpp"
cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" "${backup_root}/inputmanagerimp.hpp"
cp -p "${source_root}/apps/openmw/mwgui/savegamedialog.cpp" "${backup_root}/savegamedialog.cpp"
cp -p "${base_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
cp -p "${base_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
cp -p "${base_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"

grep -Fq prebufferSmallPs3Nif "${source_root}/components/nif/niffile.cpp"
grep -Fq OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE \
    "${source_root}/components/nifosg/nifloader.cpp"
if ! grep -Fq OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE \
    "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-image-load-phase-timing-wp1228.sh" "${source_root}"
    wp1228_applied=1
fi
if ! grep -Fq 'prebuffer_bytes=%u' "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-small-nif-prebuffer-timing-wp1231.sh" "${source_root}"
    wp1231_timing_applied=1
fi
if ! grep -Fq OPENMW_PS3_WP1249_TEXTURE_PIPELINE \
    "${source_root}/components/nifosg/nifloader.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-texture-pipeline-timing-wp1249.sh" "${source_root}"
    wp1249_applied=1
fi
[[ ! -e "${output_root}" ]] || {
    printf 'WP1249 output already exists: %s\n' "${output_root}" >&2
    exit 1
}

cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime \
    --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw \
    --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1249-v1-raw.elf"

marker_dump="$(mktemp /tmp/openmw-wp1249-strings.XXXXXX)"
strings "${output_root}/openmw-wp1249-v1-raw.elf" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1249_TEXTURE_PIPELINE schema=1' \
    'phase_us=%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu' \
    'counts=%u/%u/%u/%u/%u/%u/%u' \
    'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
    'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' \
    'prebuffer_bytes=%u' \
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
    grep -Fq "${marker}" "${marker_dump}" || {
        printf 'WP1249 marker missing: %s\n' "${marker}" >&2
        exit 1
    }
done
for retired in \
    property_kind_us= \
    node_setup_us= \
    node_metadata_us= \
    record_index_route= \
    bound_texture_profile= \
    lazy_composite= \
    composite_updaters= \
    OPENMW_PS3_WP1183; do
    if grep -Fq "${retired}" "${marker_dump}"; then
        printf 'WP1249 contains retired probe: %s\n' "${retired}" >&2
        exit 1
    fi
done
sha256sum "${output_root}/openmw-wp1249-v1-raw.elf"
