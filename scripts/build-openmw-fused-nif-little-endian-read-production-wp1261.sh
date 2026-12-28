#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
output_root="${repo_root}/artifacts/diagnostics/wp1261-fused-nif-little-endian-read-production-nativepack-v1"
backup_root="$(mktemp -d /tmp/openmw-wp1261-production-parked.XXXXXX)"
wp1253_applied=0
wp1254_applied=0
wp1255_applied=0
wp1261_applied=0
marker_dump=""
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"

restore_build_source() {
    set +e
    if [[ "${wp1261_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1261-ps3-fused-nif-little-endian-read.patch"
    fi
    if [[ "${wp1255_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1255-ps3-direct-prebuffer-hash.patch"
    fi
    if [[ "${wp1254_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1254-ps3-shared-constrained-bsa-nif.patch"
    fi
    if [[ "${wp1253_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1253-ps3-shared-constrained-bsa-dds.patch"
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
grep -Fq OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE "${source_root}/components/nifosg/nifloader.cpp"
if grep -Fq 'class SharedFileReader final' "${source_root}/components/files/constrainedfilestreambuf.hpp"; then
    printf 'WP1261 cumulative production candidate is already active in source\n' >&2
    exit 1
fi

bash "${repo_root}/scripts/apply-openmw-shared-constrained-bsa-dds-wp1253.sh" "${source_root}"
wp1253_applied=1
bash "${repo_root}/scripts/apply-openmw-shared-constrained-bsa-nif-wp1254.sh" "${source_root}"
wp1254_applied=1
bash "${repo_root}/scripts/apply-openmw-direct-prebuffer-hash-wp1255.sh" "${source_root}"
wp1255_applied=1
bash "${repo_root}/scripts/apply-openmw-fused-nif-little-endian-read-wp1261.sh" "${source_root}"
wp1261_applied=1

grep -Fq 'readLittleEndian32' "${source_root}/components/files/memorystream.hpp"
grep -Fq 'Ps3NifMemoryInputStream' "${source_root}/components/nif/niffile.cpp"
for forbidden in OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN \
    OPENMW_PS3_WP1254_SHARED_BSA_NIF_ROUTE OPENMW_PS3_WP1256_NIF_PARSE_PHASE \
    OPENMW_PS3_WP1257_NIF_RECORD_CLASS OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE \
    OPENMW_PS3_WP1259_NIF_BUFFER_PHASE OPENMW_PS3_WP1261_NIF_FUSED_LE_READ \
    direct_prebuffer_hash= prebuffer_bytes= record_index_route=; do
    if grep -R -Fq "${forbidden}" "${source_root}/components/nif" \
        "${source_root}/components/nifosg" "${source_root}/components/resource"; then
        printf 'WP1261 production source contains diagnostic marker: %s\n' "${forbidden}" >&2
        exit 1
    fi
done
[[ ! -e "${output_root}" ]] || {
    printf 'WP1261 production output already exists: %s\n' "${output_root}" >&2
    exit 1
}

cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime \
    --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw \
    --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1261-production-v1-raw.elf"

marker_dump="$(mktemp /tmp/openmw-wp1261-production-strings.XXXXXX)"
strings "${output_root}/openmw-wp1261-production-v1-raw.elf" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    OPENMW_PS3_SOFTWARE_CURSOR_DRAW \
    OPENMW_PS3_NATIVE_DISPLAY_SETTINGS_SAVE \
    OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK; do
    grep -Fq "${marker}" "${marker_dump}" || {
        printf 'WP1261 production marker missing: %s\n' "${marker}" >&2
        exit 1
    }
done
for forbidden in OPENMW_PS3_WP1183 OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE \
    OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN OPENMW_PS3_WP1254_SHARED_BSA_NIF_ROUTE \
    OPENMW_PS3_WP1256_NIF_PARSE_PHASE OPENMW_PS3_WP1257_NIF_RECORD_CLASS \
    OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE OPENMW_PS3_WP1259_NIF_BUFFER_PHASE \
    OPENMW_PS3_WP1261_NIF_FUSED_LE_READ direct_prebuffer_hash= prebuffer_bytes= \
    record_index_route= bound_texture_profile= lazy_composite= composite_updaters=; do
    if grep -Fq "${forbidden}" "${marker_dump}"; then
        printf 'WP1261 production image contains diagnostic marker: %s\n' "${forbidden}" >&2
        exit 1
    fi
done

opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW \
    "${output_root}/openmw-wp1261-production-v1-raw.elf" | awk '$2 == ".opd" { print $6 }')"
raw_sha256="$(sha256sum "${output_root}/openmw-wp1261-production-v1-raw.elf" | cut -d' ' -f1)"
printf 'WP1261_PRODUCTION_BUILD_COMPLETE output=%s opd_size=%s raw_sha256=%s\n' \
    "${output_root}" "${opd_size}" "${raw_sha256}"
