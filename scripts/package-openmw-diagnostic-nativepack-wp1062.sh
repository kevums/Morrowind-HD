#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"

source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1062-interior-transition-reclaim-nativepack-v2"
linked_elf="${output}/openmw-wp1062-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1062-interior-transition-reclaim-nativepack-v2) ;;
  *) printf 'Unsafe WP1062 nativepack output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || {
  printf 'WP1062 nativepack already exists: %s\n' "${output}" >&2
  exit 1
}
[[ -s "${source_elf}" ]] || {
  printf 'Missing raw Cell executable: %s\n' "${source_elf}" >&2
  exit 1
}

mkdir -p "${output}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1062_NATIVEPACK_COMPLETE output=%s\n' "${output}"
