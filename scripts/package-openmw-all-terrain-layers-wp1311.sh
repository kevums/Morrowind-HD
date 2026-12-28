#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${root}/artifacts/diagnostics/wp1311-all-terrain-layers-nativepack-v1"
raw="${output}/openmw-wp1311-v1-raw.elf"
linked="${output}/openmw-wp1311-v1-linked.elf"
package_root=/home/kevums/.local/ps3dev-gcc13-da9c7f75
[[ -s "${raw}" && ! -e "${linked}" && ! -e "${output}/EBOOT.BIN" ]]
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${package_root}/ppu/bin/ppu-objdump" "${raw}"
cp "${raw}" "${linked}"
"${package_root}/ppu/bin/ppu-strip" "${linked}"
"${package_root}/bin/sprxlinker" "${linked}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked}"
"${package_root}/bin/make_self_npdrm" "${linked}" "${output}/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
sha256sum "${raw}" "${linked}" "${output}/EBOOT.BIN" > "${output}/SHA256SUMS"
cat "${output}/SHA256SUMS"
