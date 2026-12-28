#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1191-distant-object-quality-nativepack-v1"
source_elf="${output}/openmw-wp1191-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1190-ps3-controller-glyphs-nativepack-v1/openmw-wp1190-raw.elf"
linked_elf="${output}/openmw-wp1191-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="156b0d38d2891336fbd98609d3bfa70c127bf1f75796fa12875c00ae9f1e96df"
expected_control_sha256="1f0b296fc00109d27f15f54984e4d5729ec3214a4a211e43fdd1447defbd0429"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1191-distant-object-quality-nativepack-v1) ;;
  *) printf 'Unsafe WP1191 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1191 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1191 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1191 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280740" ]] || {
  printf 'WP1191 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_WP1191_DISTANT_OBJECT_QUALITY \
  OPENMW_PS3_WP1190_CONTROLLER_GLYPHS \
  OPENMW_PS3_WP1188_COMPACT_WATER_GRID \
  OPENMW_PS3_WP1187_LOADED_SAVE_EXTERIOR_SETTLING \
  OPENMW_PS3_WP1120_DISTANT_NATURAL_CONTROL; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1191 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1191 image contains parked WP1183 diagnostics\n' >&2
  exit 1
fi
python3 "${root}/tools/verify_ps3_inline_savres.py" \
  --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${control_elf}" "${linked_elf}" "${eboot}" \
  > "${output}/SHA256SUMS"
printf 'WP1191_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
