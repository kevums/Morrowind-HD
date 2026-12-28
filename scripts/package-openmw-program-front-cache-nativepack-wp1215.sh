#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1215-program-front-cache-nativepack-v1"
source_elf="${output}/openmw-wp1215-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1214-software-cursor-nativepack-v1/openmw-wp1214-v1-raw.elf"
linked_elf="${output}/openmw-wp1215-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="5dce1d8a477bdd483998cdb7d32225e70cae16e7fef4e7c10079154b1f529e1b"
expected_control_sha256="8b9b59cc17ba0c241bcf0abce6609bf7de48013e73a3e74b4d426744a224f9e7"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1215-program-front-cache-nativepack-v1) ;;
  *) printf 'Unsafe WP1215 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1215 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1215 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1215 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c08" ]] || {
  printf 'WP1215 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in program_lookup_slots= program_front_lookups= \
  program_front_hits= geometry_describe_bypasses= \
  OPENMW_PS3_SOFTWARE_CURSOR \
  OPENMW_PS3_NATIVE_DISPLAY_SETTINGS_SAVE \
  OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1215 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1215 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1215_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
