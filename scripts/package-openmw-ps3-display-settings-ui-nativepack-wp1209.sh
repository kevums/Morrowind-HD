#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1209-ps3-display-settings-ui-nativepack-v1"
source_elf="${output}/openmw-wp1209-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1208-resolved-distant-model-cache-nativepack-v1/openmw-wp1208-v1-raw.elf"
linked_elf="${output}/openmw-wp1209-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="99391ff0dbd16fa09065a54dd80fc0c4eac6f6cb279d81c038d722bae72a5ee3"
expected_control_sha256="f01c1ad067096a807cb1ceba512654780118aee1c61b886e58cda5f69109fb58"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1209-ps3-display-settings-ui-nativepack-v1) ;;
  *) printf 'Unsafe WP1209 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1209 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1209 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1209 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280bf0" ]] || {
  printf 'WP1209 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_NATIVE_DISPLAY_SETTINGS_SAVE \
  'Stereo depth: disabled in 2D' \
  'Restart OpenMW to apply the new display mode' \
  OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK \
  OPENMW_PS3_WP1207_DISTANCE_CACHE_CHUNK \
  OPENMW_PS3_WP1203_WATER_UV_DRIFT_POLICY \
  OPENMW_PS3_WP1193_CONTROLLER_UI \
  stereo_ui_deferred= \
  stereo_ui_flushed=; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1209 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1209 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1209_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
