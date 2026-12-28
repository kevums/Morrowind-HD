#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"
source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1182-post-chargen-visible-ui-nativepack-v4"
linked_elf="${output}/openmw-wp1182-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
nm_tool="${PS3DEV}/ppu/bin/ppu-nm"
case "${output}" in
  "${root}"/artifacts/diagnostics/wp1182-post-chargen-visible-ui-nativepack-v4) ;;
  *) printf 'Unsafe WP1182 nativepack output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || { printf 'WP1182 nativepack exists: %s\n' "${output}" >&2; exit 1; }
[[ -s "${source_elf}" ]] || { printf 'Missing raw Cell executable: %s\n' "${source_elf}" >&2; exit 1; }
expected_raw_sha256="5cdf5c256dd38fd6e7ddea412d4a6f6c62880fc7458a4df47735b37f9e54d49a"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || {
  printf 'WP1182 raw image drifted: %s\n' "${actual_raw_sha256}" >&2; exit 1;
}
symbols="$(${nm_tool} -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1182 single-player-first image contains TES3MP session symbols\n' >&2
  exit 1
fi
for required in 'OpenMWPS3::Frontend::initializeNativeBootProfile()' \
  'MWWorld::Scene::updatePs3ExteriorReferenceResidency'; do
  if ! grep -Fq "${required}" <<<"${symbols}"; then
    printf 'WP1182 required symbol is missing: %s\n' "${required}" >&2
    exit 1
  fi
done
for marker in OPENMW_PS3_WP1059_RACE_SELECTION_COMPLETE \
  OPENMW_PS3_WP1061_CLASS_CHOICE_COMPLETE \
  OPENMW_PS3_WP1179_NEW_GAME_PANORAMA_ACTION \
  OPENMW_PS3_WP1181_CHARGEN_COMPLETION_CONFIG \
  OPENMW_PS3_WP1181_CHARGEN_COMPLETION_COMPLETE \
  OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_CONFIG \
  OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_COMPLETE \
  OPENMW_PS3_WP1182_RENDERER_READBACK_CONFIG \
  openmw_ps3_wp1182_post_chargen_visible_ui_readback_ready.txt; do
  if ! strings "${source_elf}" | grep -F "${marker}" >/dev/null; then
    printf 'WP1182 required marker is missing: %s\n' "${marker}" >&2
    exit 1
  fi
done
python3 "${root}/tools/verify_ps3_inline_savres.py" \
  --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
mkdir -p "${output}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1182_NATIVEPACK_COMPLETE output=%s\n' "${output}"
