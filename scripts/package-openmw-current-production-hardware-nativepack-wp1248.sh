#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1248-current-production-hardware-nativepack-v1"
source_elf="${output}/openmw-wp1248-v1-raw.elf"
linked_elf="${output}/openmw-wp1248-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099"

[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
    printf 'WP1248 linked output already exists: %s\n' "${output}" >&2
    exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
    printf 'WP1248 raw image drifted\n' >&2
    exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
    | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280ce0" ]] || {
    printf 'WP1248 unexpected .opd size: %s\n' "${opd_size}" >&2
    exit 1
}

marker_dump="$(mktemp /tmp/openmw-wp1248-nativepack-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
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

python3 "${root}/tools/verify_ps3_inline_savres.py" \
    --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1248_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
