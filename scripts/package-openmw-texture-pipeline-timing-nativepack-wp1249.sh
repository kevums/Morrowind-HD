#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1249-texture-pipeline-timing-nativepack-v1"
source_elf="${output}/openmw-wp1249-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1239-semantic-texture-type-cache-nativepack-v2/openmw-wp1239-v2-raw.elf"
linked_elf="${output}/openmw-wp1249-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="1e5768e7533f1cbd597b41ab712e8180cebf5ff19325db5dc9b0925a208261f8"
expected_control_sha256="063d6f3dd913f0095c53502dfe579fb955b3c8ff8cf3ba54abb7a24e8105b0ac"

[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
    printf 'WP1249 linked output already exists\n' >&2
    exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
    printf 'WP1249 raw image drifted\n' >&2
    exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
    printf 'WP1249 control image drifted\n' >&2
    exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
    | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280cf8" ]] || {
    printf 'WP1249 unexpected .opd: %s\n' "${opd_size}" >&2
    exit 1
}
marker_dump="$(mktemp /tmp/openmw-wp1249-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1249_TEXTURE_PIPELINE schema=1' \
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
for retired in property_kind_us= node_setup_us= node_metadata_us= \
    record_index_route= bound_texture_profile= lazy_composite= composite_updaters= \
    OPENMW_PS3_WP1183; do
    if grep -Fq "${retired}" "${marker_dump}"; then
        printf 'WP1249 contains retired probe: %s\n' "${retired}" >&2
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
printf 'WP1249_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
