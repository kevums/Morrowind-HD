#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1212-resource-front-cache-nativepack-v1"
source_elf="${output}/openmw-wp1212-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1211-world-phase-timing-nativepack-v1/openmw-wp1211-v1-raw.elf"
linked_elf="${output}/openmw-wp1212-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="a0e33b0a702d7b3eda52b1ae9ef9cf5c0f51206f6f3a1469917f31ce805e7239"
expected_control_sha256="0aeb3d112c4d02844b36f25f3b35267f87a25af3c752180b73601da8b70c0ffb"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1212-resource-front-cache-nativepack-v1) ;;
  *) printf 'Unsafe WP1212 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1212 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1212 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1212 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c08" ]] || {
  printf 'WP1212 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in validated_front_cache=1 \
  geometry_front_lookups= \
  texture_front_hits= \
  OPENMW_PS3_WP1211_WORLD_PHASE_TIMING \
  stereo_ui_mrt_draws= \
  OPENMW_PS3_NATIVE_DISPLAY_SETTINGS_SAVE \
  OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1212 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1212 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1212_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
