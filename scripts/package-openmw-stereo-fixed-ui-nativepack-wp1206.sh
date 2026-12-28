#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1206-stereo-fixed-ui-nativepack-v4"
source_elf="${output}/openmw-wp1206-v4-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1205-1080p-sbs-stereo-nativepack-v14/openmw-wp1205-v14-raw.elf"
linked_elf="${output}/openmw-wp1206-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="c03d991ee14bd2ee1e83f86faaa6e04efb912d95ed574f017b2bfd06ff73ba3e"
expected_control_sha256="96050fcd67ae7158e201f559597cccb0eae5dcaa79ff3913d12e16f5eecb6a33"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1206-stereo-fixed-ui-nativepack-v4) ;;
  *) printf 'Unsafe WP1206 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1206 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1206 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1206 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280b00" ]] || {
  printf 'WP1206 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_WP1205_1080P_SBS_REQUEST \
  OPENMW_PS3_STEREO_TARGETS \
  fixed_ui_authoritative_duplications= \
  fixed_ui_redundant_suppressions= \
  OPENMW_PS3_WP1203_WATER_UV_DRIFT_POLICY \
  OPENMW_PS3_WP1203_WATER_UV_DRIFT_NATIVE \
  OPENMW_PS3_WP1202_COARSE_CANDIDATE_REFILL \
  OPENMW_PS3_WP1198_VISIBLE_WATER_CADENCE \
  OPENMW_PS3_WP1197_ADAPTIVE_OBJECT_PAGING \
  OPENMW_PS3_WP1195_BOUNDED_DISTANT_TERRAIN \
  OPENMW_PS3_WP1193_CONTROLLER_UI; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1206 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1206 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1206_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
