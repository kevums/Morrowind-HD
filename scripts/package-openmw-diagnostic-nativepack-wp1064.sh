#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"

source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1064-minsizerel-single-player-nativepack-v12"
linked_elf="${output}/openmw-wp1064-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
nm_tool="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-nm"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1064-minsizerel-single-player-nativepack-v12) ;;
  *) printf 'Unsafe WP1064 nativepack output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || {
  printf 'WP1064 nativepack already exists: %s\n' "${output}" >&2
  exit 1
}
[[ -s "${source_elf}" ]] || {
  printf 'Missing raw Cell executable: %s\n' "${source_elf}" >&2
  exit 1
}

symbols="$(${nm_tool} -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1064 raw image still contains TES3MP session symbols\n' >&2
  exit 1
fi
if ! grep -q 'wp1063LegacyDiagnosticProgramCache' <<<"${symbols}"; then
  printf 'WP1064 lost the lazy legacy diagnostic cache\n' >&2
  exit 1
fi
for legacy in \
  'traceWp999SkyLeafContract.*programCache' \
  'traceWp974TerrainBlendBridgeRejection.*DiagnosticProgramCache' \
  'traceWp977TerrainBlendDeepRejection.*diagnosticProgramCache'; do
  if grep -q "${legacy}" <<<"${symbols}"; then
    printf 'WP1064 still contains an eager legacy cache: %s\n' "${legacy}" >&2
    exit 1
  fi
done

python3 "${root}/tools/verify_ps3_inline_savres.py" \
  --objdump "${PS3DEV}/ppu/bin/ppu-objdump" \
  "${source_elf}"

mkdir -p "${output}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1064_NATIVEPACK_COMPLETE output=%s\n' "${output}"
