#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1198-visible-water-cadence-nativepack-v1"
source_elf="${output}/openmw-wp1198-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1197-adaptive-object-paging-nativepack-v3/openmw-wp1197-v3-raw.elf"
linked_elf="${output}/openmw-wp1198-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="02a58bd3d0a5e192aef5e5c1212e7b4c70145a72fa88eb62b5dfd8cec49864a9"
expected_control_sha256="890a5eafacb25ab65f743dc91879018fb9d79c9116af564bece7ec5ff4a64181"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1198-visible-water-cadence-nativepack-v1) ;;
  *) printf 'Unsafe WP1198 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1198 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1198 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1198 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280998" ]] || {
  printf 'WP1198 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_WP1198_VISIBLE_WATER_CADENCE \
  OPENMW_PS3_WP1197_ADAPTIVE_OBJECT_PAGING \
  OPENMW_PS3_WP1196_BOUNDED_OBJECT_PAGING \
  OPENMW_PS3_WP1195_BOUNDED_DISTANT_TERRAIN \
  OPENMW_PS3_WP1193_CONTROLLER_UI \
  OPENMW_PS3_WP1192_SHARED_WATER_FRAMES \
  OPENMW_PS3_WP1188_COMPACT_WATER_GRID; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1198 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1198 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1198_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
