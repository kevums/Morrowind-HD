#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1217-object-chunk-timing-nativepack-v1"
source_elf="${output}/openmw-wp1217-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1216-rsx-software-cursor-nativepack-v2/openmw-wp1216-v2-raw.elf"
linked_elf="${output}/openmw-wp1217-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="54b52cb72ebf46a133a4201309902cc6d70fcba876059d11b855e6dadc72e737"
expected_control_sha256="352c23901fb340473caadabd5d4d2e95873a51f7db536e8db5842a52e80533b9"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1217-object-chunk-timing-nativepack-v1) ;;
  *) printf 'Unsafe WP1217 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1217 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1217 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1217 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c38" ]] || {
  printf 'WP1217 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
marker_dump="$(mktemp /tmp/openmw-wp1217-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in \
  'OPENMW_PS3_WP1217_OBJECT_CHUNK_TIMING schema=1' \
  'candidate_set=unchanged' \
  'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
  OPENMW_PS3_SOFTWARE_CURSOR_SUBMIT \
  OPENMW_PS3_SOFTWARE_CURSOR_DRAW \
  'program_front_hits=' \
  'OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK'; do
  grep -Fq "${marker}" "${marker_dump}" || {
    printf 'WP1217 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
if grep -Fq 'OPENMW_PS3_WP1183' "${marker_dump}"; then
  printf 'WP1217 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1217_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
