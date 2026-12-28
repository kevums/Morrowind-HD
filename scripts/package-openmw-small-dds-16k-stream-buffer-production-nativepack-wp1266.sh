#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
package_label="${OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LABEL:-WP1266}"
output_root="${OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1266-small-dds-16k-stream-buffer-production-nativepack-v1}"
source_elf="${output_root}/${OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_NAME:-openmw-wp1266-production-v1-raw.elf}"
linked_elf="${output_root}/${OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LINKED_NAME:-openmw-wp1266-production-v1-linked.elf}"
eboot="${output_root}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="${OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_SHA256:-3f3df299111ebb948c90853ef7c8b0b608a74e392cf52c54387ed15413649585}"
expected_opd_size="${OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OPD_SIZE:-280f50}"

[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
    printf '%s production linked output already exists\n' "${package_label}" >&2
    exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
    printf '%s production raw image drifted\n' "${package_label}" >&2
    exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "${expected_opd_size}" ]] || {
    printf '%s production unexpected .opd: %s\n' "${package_label}" "${opd_size}" >&2
    exit 1
}

marker_dump="$(mktemp /tmp/openmw-wp1266-production-package-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
    grep -Fq "${marker}" "${marker_dump}" || {
        printf 'WP1266 production marker missing: %s\n' "${marker}" >&2
        exit 1
    }
done
for forbidden in OPENMW_PS3_WP1183 OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE \
    OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN OPENMW_PS3_WP1254_SHARED_BSA_NIF_ROUTE \
    OPENMW_PS3_WP1256_NIF_PARSE_PHASE OPENMW_PS3_WP1257_NIF_RECORD_CLASS \
    OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE OPENMW_PS3_WP1259_NIF_BUFFER_PHASE \
    OPENMW_PS3_WP1261_NIF_FUSED_LE_READ OPENMW_PS3_WP1262_DDS_READ_PHASE \
    OPENMW_PS3_WP1263_SHARED_BSA_READ_PHASE OPENMW_PS3_WP1265_DDS_LOGICAL \
    OPENMW_PS3_WP1266_SMALL_DDS_STREAM_BUFFER OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED \
    OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ \
    OPENMW_PS3_WP1278_CURRENT_OSG_GRAPH_PHASE OPENMW_PS3_WP1281_OSG_ARRAY_PROFILE \
    OPENMW_PS3_WP1282_NIGEOMETRY_RESIDUAL_PROFILE OPENMW_PS3_WP1283_OSG_ARRAY_SETTER_PROFILE \
    OPENMW_PS3_WP1288_OSG_SETTER_CLOCK_CONTROL OPENMW_PS3_WP1289_OSG_SETTER_SUBPHASE_PROFILE \
    OPENMW_PS3_WP1290_VBO_INTERNAL_PROFILE openmw_ps3_wp1289_osg_setter_profile_begin \
    openmw_ps3_wp1290_vbo_profile_begin \
    direct_prebuffer_hash= prebuffer_bytes= \
    record_index_route= bound_texture_profile= lazy_composite= composite_updaters=; do
    if grep -Fq "${forbidden}" "${marker_dump}"; then
        printf 'WP1266 production image contains diagnostic marker: %s\n' "${forbidden}" >&2
        exit 1
    fi
done

python3 "${repo_root}/tools/verify_ps3_inline_savres.py" \
    --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${repo_root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${linked_elf}" "${eboot}" > "${output_root}/SHA256SUMS"
printf '%s_PRODUCTION_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
    "${package_label}" "${output_root}" "${opd_size}"
