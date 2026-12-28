#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"

source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1077-office-insert-npc-heap-nativepack-v1"
linked_elf="${output}/openmw-wp1077-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
nm_tool="${PS3DEV}/ppu/bin/ppu-nm"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1077-office-insert-npc-heap-nativepack-v1) ;;
  *) printf 'Unsafe WP1077 nativepack output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || {
  printf 'WP1077 nativepack already exists: %s\n' "${output}" >&2
  exit 1
}
[[ -s "${source_elf}" ]] || {
  printf 'Missing raw Cell executable: %s\n' "${source_elf}" >&2
  exit 1
}

expected_raw_sha256="df52fb4431cac65d7c608c1f38b069bcc8298f09ce0723c83b619a12d6bbd65d"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || {
  printf 'WP1077 raw image drifted: %s\n' "${actual_raw_sha256}" >&2
  exit 1
}

symbols="$(${nm_tool} -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1077 single-player-first image contains TES3MP session symbols\n' >&2
  exit 1
fi
for required in \
  'OpenMWPS3::Frontend::initializeNativeBootProfile()' \
  'MWRender::Objects::insertNPC' \
  'wp1063LegacyDiagnosticProgramCache'; do
  if ! grep -Fq "${required}" <<<"${symbols}"; then
    printf 'WP1077 required symbol is missing: %s\n' "${required}" >&2
    exit 1
  fi
done
if ! strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1077_OFFICE_NPC_ANIMATION_HEAP' >/dev/null; then
  printf 'WP1077 office NPC-animation heap trace marker is missing\n' >&2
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
printf 'WP1077_NATIVEPACK_COMPLETE output=%s\n' "${output}"
