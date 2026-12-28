#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"

source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1081-office-scene-cache-reclaim-nativepack-v1"
linked_elf="${output}/openmw-wp1081-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
nm_tool="${PS3DEV}/ppu/bin/ppu-nm"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1081-office-scene-cache-reclaim-nativepack-v1) ;;
  *) printf 'Unsafe WP1081 nativepack output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || {
  printf 'WP1081 nativepack already exists: %s\n' "${output}" >&2
  exit 1
}
[[ -s "${source_elf}" ]] || {
  printf 'Missing raw Cell executable: %s\n' "${source_elf}" >&2
  exit 1
}

expected_raw_sha256="b40d634317e84f546fe15ac046d56163168a73a9ccb1c5c7d7db217b6a1a43bb"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || {
  printf 'WP1081 raw image drifted: %s\n' "${actual_raw_sha256}" >&2
  exit 1
}

symbols="$(${nm_tool} -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1081 single-player-first image contains TES3MP session symbols\n' >&2
  exit 1
fi
for required in \
  'OpenMWPS3::Frontend::initializeNativeBootProfile()' \
  'MWRender::Objects::insertNPC' \
  'wp1063LegacyDiagnosticProgramCache'; do
  if ! grep -Fq "${required}" <<<"${symbols}"; then
    printf 'WP1081 required symbol is missing: %s\n' "${required}" >&2
    exit 1
  fi
done
if ! strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1081_OFFICE_SCENE_CACHE_RECLAIM' >/dev/null; then
  printf 'WP1081 office scene-cache reclaim marker is missing\n' >&2
  exit 1
fi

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
printf 'WP1081_NATIVEPACK_COMPLETE output=%s\n' "${output}"
