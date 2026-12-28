#!/usr/bin/env bash
set -euo pipefail
repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
output_root="${repo_root}/artifacts/diagnostics/wp1235-nigeometry-array-subphase-timing-nativepack-v1"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
backup_root="$(mktemp -d /tmp/openmw-wp1235-parked.XXXXXX)"
wp1228_applied=0
wp1232_applied=0
wp1233_applied=0
wp1235_applied=0
marker_dump=""
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"
restore_build_source() {
    if [[ "${wp1235_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1235-ps3-nigeometry-array-subphase-timing.patch"
    fi
    if [[ "${wp1233_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1233-ps3-nigeometry-subphase-timing.patch"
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
if ! grep -Fq 'geometry_primitive_us=%llu' "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-nigeometry-subphase-timing-wp1233.sh" "${source_root}"
    wp1233_applied=1
fi
if ! grep -Fq 'array_vertex_us=%llu array_normal_us=%llu' "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-nigeometry-array-subphase-timing-wp1235.sh" "${source_root}"
    wp1235_applied=1
fi
[[ ! -e "${output_root}" ]] || { printf 'WP1235 output already exists: %s\n' "${output_root}" >&2; exit 1; }
cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1235-v1-raw.elf"
marker_dump="$(mktemp /tmp/openmw-wp1235-strings.XXXXXX)"
strings "${output_root}/openmw-wp1235-v1-raw.elf" > "${marker_dump}"
for marker in 'array_vertex_us=%llu array_normal_us=%llu' 'vertex_elements=%llu normal_elements=%llu' \
  'geometry_primitive_us=%llu' 'loader_us=%llu property_us=%llu' \
  'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1'; do
    grep -Fq "${marker}" "${marker_dump}" || { printf 'WP1235 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
if grep -Fq 'uv_bindings=%u uv_arrays=%u uv_reuses=%u' "${marker_dump}"; then
    printf 'WP1235 image contains rejected WP1234 candidate\n' >&2
    exit 1
fi
if grep -Fq OPENMW_PS3_WP1183 "${marker_dump}"; then
    printf 'WP1235 image contains parked WP1183 diagnostics\n' >&2
    exit 1
fi
sha256sum "${output_root}/openmw-wp1235-v1-raw.elf"
