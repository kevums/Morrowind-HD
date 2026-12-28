#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1193-ps3-controller-ui-nativepack-v2"
source_elf="${output}/openmw-wp1193-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1192-shared-water-frames-nativepack-v1/openmw-wp1192-raw.elf"
linked_elf="${output}/openmw-wp1193-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="5fc6aa19ae031ab6abf7bbf0db42185877a9450c43c1b5ad15c762196740642c"
expected_control_sha256="8c94fd327b64e695daaab0f25f75a3d5a4431f77f292c5634e203a64739c63e4"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1193-ps3-controller-ui-nativepack-v2) ;;
  *) printf 'Unsafe WP1193 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
  printf 'WP1193 linked output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1193 raw image drifted\n' >&2; exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
  printf 'WP1193 control image drifted\n' >&2; exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280740" ]] || {
  printf 'WP1193 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_WP1193_CONTROLLER_UI \
  OPENMW_PS3_WP1192_SHARED_WATER_FRAMES \
  OPENMW_PS3_WP1191_DISTANT_OBJECT_QUALITY \
  OPENMW_PS3_WP1190_CONTROLLER_GLYPHS \
  OPENMW_PS3_WP1188_COMPACT_WATER_GRID; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1193 marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
for label in Cross Circle Square Triangle Select Start L1 R1 L2 R2 L3 R3; do
  strings -n 2 "${source_elf}" | grep -Fx "${label}" >/dev/null || {
    printf 'WP1193 PS3 binding label missing: %s\n' "${label}" >&2; exit 1
  }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1183' >/dev/null; then
  printf 'WP1193 image contains parked WP1183 diagnostics\n' >&2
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
printf 'WP1193_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
