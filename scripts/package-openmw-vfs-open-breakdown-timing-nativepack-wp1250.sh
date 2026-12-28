#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1250-vfs-open-breakdown-timing-nativepack-v1"
source_elf="${output}/openmw-wp1250-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1239-semantic-texture-type-cache-nativepack-v2/openmw-wp1239-v2-raw.elf"
linked_elf="${output}/openmw-wp1250-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="b547a027993841567a834b1ca3b427409a89729f07f301c7357671ec440b3982"
expected_control_sha256="063d6f3dd913f0095c53502dfe579fb955b3c8ff8cf3ba54abb7a24e8105b0ac"

[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
    printf 'WP1250 linked output already exists\n' >&2
    exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
    printf 'WP1250 raw image drifted\n' >&2
    exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
    printf 'WP1250 control image drifted\n' >&2
    exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
    | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280d10" ]] || {
    printf 'WP1250 unexpected .opd: %s\n' "${opd_size}" >&2
    exit 1
}
marker_dump="$(mktemp /tmp/openmw-wp1250-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN schema=1' \
    'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
    'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' \
    'prebuffer_bytes=%u' \
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
    grep -Fq "${marker}" "${marker_dump}" || {
        printf 'WP1250 marker missing: %s\n' "${marker}" >&2
        exit 1
    }
done
for retired in OPENMW_PS3_WP1249_TEXTURE_PIPELINE property_kind_us= node_setup_us= \
    node_metadata_us= record_index_route= bound_texture_profile= lazy_composite= \
    composite_updaters= OPENMW_PS3_WP1183; do
    if grep -Fq "${retired}" "${marker_dump}"; then
        printf 'WP1250 contains retired probe: %s\n' "${retired}" >&2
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
printf 'WP1250_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
