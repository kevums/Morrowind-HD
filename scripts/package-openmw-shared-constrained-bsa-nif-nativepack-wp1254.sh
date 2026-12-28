#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1254-shared-constrained-bsa-nif-nativepack-v1"
source_elf="${output}/openmw-wp1254-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1253-shared-constrained-bsa-dds-nativepack-v1/openmw-wp1253-v1-raw.elf"
linked_elf="${output}/openmw-wp1254-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="0c00cef2529d341a746a0872918d7463c9d47330e445600d651c98a2c300d719"
expected_control_sha256="436c501a7c0de740c1a93d3623d1b790f270e2a234e8a89273f9d1fd75c79cdf"

[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
    printf 'WP1254 linked output already exists\n' >&2
    exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
    printf 'WP1254 raw image drifted\n' >&2
    exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
    printf 'WP1254 control image drifted\n' >&2
    exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
    | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280e30" ]] || {
    printf 'WP1254 unexpected .opd: %s\n' "${opd_size}" >&2
    exit 1
}
marker_dump="$(mktemp /tmp/openmw-wp1254-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1254_SHARED_BSA_DDS_ROUTE schema=1' \
    'OPENMW_PS3_WP1254_SHARED_BSA_NIF_ROUTE schema=1' \
    'OPENMW_PS3_WP1254_SHARED_READER schema=1' \
    'OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN schema=1' \
    'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
    'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' \
    'prebuffer_bytes=%u' \
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
    grep -Fq "${marker}" "${marker_dump}" || {
        printf 'WP1254 marker missing: %s\n' "${marker}" >&2
        exit 1
    }
done
for retired in OPENMW_PS3_WP1253_SHARED_BSA_ROUTE OPENMW_PS3_WP1253_SHARED_READER \
    OPENMW_PS3_WP1252_SHARED_BSA_DDS OPENMW_PS3_WP1249_TEXTURE_PIPELINE \
    property_kind_us= node_setup_us= node_metadata_us= record_index_route= \
    bound_texture_profile= lazy_composite= composite_updaters= OPENMW_PS3_WP1183; do
    if grep -Fq "${retired}" "${marker_dump}"; then
        printf 'WP1254 contains retired probe: %s\n' "${retired}" >&2
        exit 1
    fi
done

python3 "${root}/tools/verify_ps3_inline_savres.py" \
    --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${control_elf}" "${linked_elf}" "${eboot}" \
    > "${output}/SHA256SUMS"
printf 'WP1254_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
