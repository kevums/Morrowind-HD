#!/usr/bin/env bash
set -euo pipefail
repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
output_root="${repo_root}/artifacts/diagnostics/wp1247-compact-record-index-active-nativepack-v1"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
backup_root="$(mktemp -d /tmp/openmw-wp1247-source.XXXXXX)"
marker_dump=""
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"
restore_build_source() {
    if [[ -n "${marker_dump}" ]]; then rm -f "${marker_dump}"; fi
    cp -p "${backup_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
    cp -p "${backup_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
    cp -p "${backup_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
    cp -p "${backup_root}/niffile.cpp" "${source_root}/components/nif/niffile.cpp"
    cp -p "${backup_root}/niffile.hpp" "${source_root}/components/nif/niffile.hpp"
    cp -p "${backup_root}/imagemanager.cpp" "${source_root}/components/resource/imagemanager.cpp"
    cp -p "${backup_root}/imagemanager.hpp" "${source_root}/components/resource/imagemanager.hpp"
    cp -p "${backup_root}/nifloader.cpp" "${source_root}/components/nifosg/nifloader.cpp"
    cp -p "${backup_root}/nifloader.hpp" "${source_root}/components/nifosg/nifloader.hpp"
    cp -p "${backup_root}/matrixtransform.cpp" "${source_root}/components/nifosg/matrixtransform.cpp"
    cp -p "${backup_root}/matrixtransform.hpp" "${source_root}/components/nifosg/matrixtransform.hpp"
    cp -p "${backup_root}/particle.cpp" "${source_root}/components/nifosg/particle.cpp"
    cp -p "${backup_root}/scenemanager.cpp" "${source_root}/components/resource/scenemanager.cpp"
    touch "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" \
        "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" \
        "${source_root}/apps/openmw/mwgui/savegamedialog.cpp" \
        "${source_root}/components/nif/niffile.cpp" "${source_root}/components/nif/niffile.hpp" \
        "${source_root}/components/resource/imagemanager.cpp" \
        "${source_root}/components/resource/imagemanager.hpp" \
        "${source_root}/components/nifosg/nifloader.cpp" \
        "${source_root}/components/nifosg/nifloader.hpp" \
        "${source_root}/components/nifosg/matrixtransform.cpp" \
        "${source_root}/components/nifosg/matrixtransform.hpp" \
        "${source_root}/components/nifosg/particle.cpp" \
        "${source_root}/components/resource/scenemanager.cpp"
    rm -rf "${backup_root}"
}
cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" "${backup_root}/inputmanagerimp.cpp"
cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" "${backup_root}/inputmanagerimp.hpp"
cp -p "${source_root}/apps/openmw/mwgui/savegamedialog.cpp" "${backup_root}/savegamedialog.cpp"
cp -p "${source_root}/components/nif/niffile.cpp" "${backup_root}/niffile.cpp"
cp -p "${source_root}/components/nif/niffile.hpp" "${backup_root}/niffile.hpp"
cp -p "${source_root}/components/resource/imagemanager.cpp" "${backup_root}/imagemanager.cpp"
cp -p "${source_root}/components/resource/imagemanager.hpp" "${backup_root}/imagemanager.hpp"
cp -p "${source_root}/components/nifosg/nifloader.cpp" "${backup_root}/nifloader.cpp"
cp -p "${source_root}/components/nifosg/nifloader.hpp" "${backup_root}/nifloader.hpp"
cp -p "${source_root}/components/nifosg/matrixtransform.cpp" "${backup_root}/matrixtransform.cpp"
cp -p "${source_root}/components/nifosg/matrixtransform.hpp" "${backup_root}/matrixtransform.hpp"
cp -p "${source_root}/components/nifosg/particle.cpp" "${backup_root}/particle.cpp"
cp -p "${source_root}/components/resource/scenemanager.cpp" "${backup_root}/scenemanager.cpp"
trap restore_build_source EXIT
cp -p "${base_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
cp -p "${base_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
cp -p "${base_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
grep -Fq OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE "${source_root}/components/nifosg/nifloader.cpp"
grep -Fq prebufferSmallPs3Nif "${source_root}/components/nif/niffile.cpp"
grep -Fq '#if defined(__PSL1GHT__)' "${source_root}/components/nifosg/matrixtransform.hpp"
grep -Fq 'unsigned int mPs3RecordIndex{ ~0u };' "${source_root}/components/nifosg/matrixtransform.hpp"
grep -Fq 'transform->setPs3RecordIndex(nifNode->mRecordIndex);' "${source_root}/components/nifosg/nifloader.cpp"
grep -Fq 'recordIndexFound = transform->getPs3RecordIndex(recordIndex);' "${source_root}/components/nifosg/particle.cpp"
if grep -Fq '__CELLOS_LV2__' "${source_root}/components/nifosg/matrixtransform.hpp" \
        "${source_root}/components/nifosg/matrixtransform.cpp" \
        "${source_root}/components/nifosg/nifloader.cpp" "${source_root}/components/nifosg/particle.cpp"; then
    printf 'WP1247 source contains the inactive legacy guard\n' >&2
    exit 1
fi
if grep -Fq OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE "${source_root}/components/resource/scenemanager.cpp"; then
    printf 'WP1247 source contains an active image timing overlay\n' >&2
    exit 1
fi
if grep -Fq 'record_index_route=%u/%u/%u' "${source_root}/components/resource/scenemanager.cpp"; then
    printf 'WP1247 source contains an active record-index timing overlay\n' >&2
    exit 1
fi
bash "${repo_root}/scripts/apply-openmw-image-load-phase-timing-wp1228.sh" "${source_root}"
bash "${repo_root}/scripts/apply-openmw-small-nif-prebuffer-timing-wp1231.sh" "${source_root}"
bash "${repo_root}/scripts/apply-openmw-compact-record-index-active-timing-wp1247.sh" "${source_root}"
[[ ! -e "${output_root}" ]] || { printf 'WP1247 output already exists: %s\n' "${output_root}" >&2; exit 1; }
cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1247-v1-raw.elf"
marker_dump="$(mktemp /tmp/openmw-wp1247-strings.XXXXXX)"
strings "${output_root}/openmw-wp1247-v1-raw.elf" > "${marker_dump}"
for marker in 'record_index_route=%u/%u/%u' \
  'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
  'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1' 'prebuffer_bytes=%u' \
  'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' 'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
  OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
    grep -Fq "${marker}" "${marker_dump}" || { printf 'WP1247 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
for retired in 'bound_texture_profile=%u/%u/%u/%u/%u/%u/%u/%u' \
  'lazy_composite=%u/%u/%u' 'composite_updaters=%u/%u/%u' \
  'loader_us=%llu property_us=%llu' 'node_setup_us=%llu' 'node_metadata_us=%llu' \
  'OPENMW_PS3_WP1238_TEXTURE_PROPERTY_PHASE' 'property_kind_us=%llu' \
  'geometry_primitive_us=%llu' 'array_seen=%u/%u/%u/%u' 'OPENMW_PS3_WP1183'; do
    if grep -Fq "${retired}" "${marker_dump}"; then printf 'WP1247 contains retired probe: %s\n' "${retired}" >&2; exit 1; fi
done
sha256sum "${output_root}/openmw-wp1247-v1-raw.elf"
