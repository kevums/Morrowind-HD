#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1243-reserve-nif-child-storage-nativepack-v3"
source_elf="${output}/openmw-wp1243-v3-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1231-small-nif-prebuffer-nativepack-v1/openmw-wp1231-v1-raw.elf"
linked_elf="${output}/openmw-wp1243-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="a6132f93589fe663fd41bac4e1d785d83480c997d2ce23c12c6076de55ce5a92"
expected_control_sha256="b58fb8a195169eb79b697d5ca1d630c3bc4590dc1c4f4fd434b52c0233d7a7e0"
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || { printf 'WP1243 linked output exists\n' >&2; exit 1; }
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || { printf 'WP1243 raw drifted\n' >&2; exit 1; }
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || { printf 'WP1243 control drifted\n' >&2; exit 1; }
[[ "${expected_raw_sha256}" != "063d6f3dd913f0095c53502dfe579fb955b3c8ff8cf3ba54abb7a24e8105b0ac" ]] || {
    printf 'WP1243 active raw unexpectedly matches the inactive v1/control image\n' >&2
    exit 1
}
grep -Fq '#ifdef __PSL1GHT__' "${root}/overlays/openmw-0.51.0/wp1243-ps3-reserve-nif-child-storage.patch"
if grep -Fq '__CELLOS_LV2__' "${root}/overlays/openmw-0.51.0/wp1243-ps3-reserve-nif-child-storage.patch"; then
    printf 'WP1243 active overlay contains the inactive PS3 guard\n' >&2
    exit 1
fi
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280cf8" ]] || { printf 'WP1243 unexpected .opd: %s\n' "${opd_size}" >&2; exit 1; }
marker_dump="$(mktemp /tmp/openmw-wp1243-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in 'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
  'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1' 'prebuffer_bytes=%u' \
  'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' \
  'OPENMW_PS3_SOFTWARE_CURSOR schema=2' OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
    grep -Fq "${marker}" "${marker_dump}" || { printf 'WP1243 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
for retired in 'OPENMW_PS3_WP1238_TEXTURE_PROPERTY_PHASE' 'property_kind_us=%llu' \
  'geometry_primitive_us=%llu' 'array_seen=%u/%u/%u/%u' 'node_setup_us=%llu' \
  'node_metadata_us=%llu'; do
    if grep -Fq "${retired}" "${marker_dump}"; then printf 'WP1243 contains retired probe: %s\n' "${retired}" >&2; exit 1; fi
done
if grep -Fq OPENMW_PS3_WP1183 "${marker_dump}"; then printf 'WP1243 contains parked WP1183 diagnostics\n' >&2; exit 1; fi
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${control_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1243_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
