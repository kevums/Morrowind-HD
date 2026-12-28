#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1211-world-phase-timing-nativepack-v1"
source_elf="${output}/openmw-wp1211-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1210-stereo-ui-mrt-nativepack-v1/openmw-wp1210-v1-raw.elf"
linked_elf="${output}/openmw-wp1211-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="0aeb3d112c4d02844b36f25f3b35267f87a25af3c752180b73601da8b70c0ffb"
expected_control_sha256="f2951e9540cb2575ab0e6563f280946b93fce1fb045b3d93b14caf48ca6da1d0"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1211-world-phase-timing-nativepack-v1) ;;
  *) printf 'Unsafe WP1211 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1211 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1211 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1211 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c08" ]] || {
  printf 'WP1211 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_WP1211_WORLD_PHASE_TIMING \
  extract_submit_us= \
  geometry_uploads= \
  stereo_ui_mrt_draws= \
  OPENMW_PS3_NATIVE_DISPLAY_SETTINGS_SAVE \
  OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1211 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1211 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1211_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
