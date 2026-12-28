#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1214-software-cursor-nativepack-v1"
source_elf="${output}/openmw-wp1214-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1213-geometry-plan-reuse-nativepack-v1/openmw-wp1213-v1-raw.elf"
linked_elf="${output}/openmw-wp1214-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="8b9b59cc17ba0c241bcf0abce6609bf7de48013e73a3e74b4d426744a224f9e7"
expected_control_sha256="e17e6c920c70c9d889b4f62c3eab0ac245975490e58ff51a9c95518067c97a3c"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1214-software-cursor-nativepack-v1) ;;
  *) printf 'Unsafe WP1214 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1214 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1214 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1214 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c08" ]] || {
  printf 'WP1214 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_SOFTWARE_CURSOR \
  geometry_describe_bypasses= OPENMW_PS3_WP1211_WORLD_PHASE_TIMING \
  geometry_front_hits= texture_front_hits= stereo_ui_mrt_draws= \
  OPENMW_PS3_NATIVE_DISPLAY_SETTINGS_SAVE \
  OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1214 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1214 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1214_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
