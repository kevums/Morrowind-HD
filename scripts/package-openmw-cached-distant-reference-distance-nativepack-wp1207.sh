#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1207-cached-distant-reference-distance-nativepack-v1"
source_elf="${output}/openmw-wp1207-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1206-stereo-fixed-ui-nativepack-v4/openmw-wp1206-v4-raw.elf"
linked_elf="${output}/openmw-wp1207-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="638387bc682c8d9b5fdc4e6d9037673a81887ee441c0f85d9ab0d8b3bf02fa98"
expected_control_sha256="c03d991ee14bd2ee1e83f86faaa6e04efb912d95ed574f017b2bfd06ff73ba3e"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1207-cached-distant-reference-distance-nativepack-v1) ;;
  *) printf 'Unsafe WP1207 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1207 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1207 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1207 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280ab8" ]] || {
  printf 'WP1207 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_WP1207_CACHED_DISTANT_REFERENCE_DISTANCE \
  OPENMW_PS3_WP1207_DISTANCE_CACHE_CHUNK \
  OPENMW_PS3_WP1203_WATER_UV_DRIFT_POLICY \
  OPENMW_PS3_WP1203_WATER_UV_DRIFT_NATIVE \
  OPENMW_PS3_WP1202_COARSE_CANDIDATE_REFILL \
  OPENMW_PS3_WP1193_CONTROLLER_UI \
  stereo_ui_deferred= \
  stereo_ui_flushed=; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1207 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1207 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1207_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
