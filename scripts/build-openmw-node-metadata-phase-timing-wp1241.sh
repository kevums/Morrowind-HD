#!/usr/bin/env bash
set -euo pipefail
repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
output_root="${repo_root}/artifacts/diagnostics/wp1241-node-metadata-phase-timing-nativepack-v1"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
backup_root="$(mktemp -d /tmp/openmw-wp1241-parked.XXXXXX)"
wp1228_applied=0
wp1232_applied=0
wp1240_applied=0
wp1241_applied=0
marker_dump=""
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"
restore_build_source() {
    if [[ "${wp1241_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1241-ps3-node-metadata-phase-timing.patch"
    fi
    if [[ "${wp1240_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1240-ps3-node-setup-phase-timing.patch"
    fi
    if [[ "${wp1232_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1232-ps3-osg-conversion-phase-timing.patch"
    fi
    if [[ "${wp1228_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1228-ps3-image-load-phase-timing.patch"
    fi
    if [[ -n "${marker_dump}" ]]; then rm -f "${marker_dump}"; fi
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
if ! grep -Fq OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-image-load-phase-timing-wp1228.sh" "${source_root}"
    wp1228_applied=1
fi
if ! grep -Fq 'loader_us=%llu property_us=%llu' "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-osg-conversion-phase-timing-wp1232.sh" "${source_root}"
    wp1232_applied=1
fi
if ! grep -Fq 'node_setup_us=%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu' "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-node-setup-phase-timing-wp1240.sh" "${source_root}"
    wp1240_applied=1
fi
if ! grep -Fq 'node_metadata_us=%llu/%llu/%llu/%llu/%llu' "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-node-metadata-phase-timing-wp1241.sh" "${source_root}"
    wp1241_applied=1
fi
[[ ! -e "${output_root}" ]] || { printf 'WP1241 output already exists: %s\n' "${output_root}" >&2; exit 1; }
cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1241-v1-raw.elf"
marker_dump="$(mktemp /tmp/openmw-wp1241-strings.XXXXXX)"
strings "${output_root}/openmw-wp1241-v1-raw.elf" > "${marker_dump}"
for marker in 'node_metadata_us=%llu/%llu/%llu/%llu/%llu' \
  'node_metadata_counts=%u/%u/%u/%u/%u' \
  'node_setup_us=%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu' \
  'node_setup_counts=%u/%u/%u/%u/%u/%u' 'loader_us=%llu property_us=%llu' \
  'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1'; do
    grep -Fq "${marker}" "${marker_dump}" || { printf 'WP1241 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
for retired in 'property_kind_us=%llu' 'texture_setup_us=%llu' 'geometry_primitive_us=%llu' \
  'array_vertex_us=%llu' 'array_seen=%u/%u/%u/%u' 'uv_bindings=%u uv_arrays=%u uv_reuses=%u'; do
    if grep -Fq "${retired}" "${marker_dump}"; then printf 'WP1241 contains retired probe: %s\n' "${retired}" >&2; exit 1; fi
done
if grep -Fq OPENMW_PS3_WP1183 "${marker_dump}"; then
    printf 'WP1241 image contains parked WP1183 diagnostics\n' >&2
    exit 1
fi
sha256sum "${output_root}/openmw-wp1241-v1-raw.elf"
