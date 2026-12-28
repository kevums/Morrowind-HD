#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"
source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1110-atmosphere-opaque-repair-nativepack-v1"
linked_elf="${output}/openmw-wp1110-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
case "${output}" in
  "${root}"/artifacts/diagnostics/wp1110-atmosphere-opaque-repair-nativepack-v1) ;;
  *) printf 'Unsafe WP1110 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || { printf 'WP1110 nativepack exists: %s\n' "${output}" >&2; exit 1; }
expected_raw_sha256="11285eebb7cce3fa057887875d554bef8a705f15e1ad2bd8dfa4709e6027a738"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || { printf 'WP1110 raw drift: %s\n' "${actual_raw_sha256}" >&2; exit 1; }
symbols="$(${PS3DEV}/ppu/bin/ppu-nm -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1110 image contains TES3MP session symbols\n' >&2; exit 1
fi
for marker in OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_CONFIG \
  OPENMW_PS3_WP1103_TERRAIN_BRANCH_FREE_LIGHTING \
  OPENMW_PS3_WP1110_ATMOSPHERE_OPAQUE_REPAIR; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || { printf 'WP1110 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
mkdir -p "${output}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1110_NATIVEPACK_COMPLETE output=%s\n' "${output}"
