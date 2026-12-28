#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
sdk=/home/kevums/.local/ps3dev-gcc13-da9c7f75
host=/home/kevums/.local/ps3dev-host-tools-e965e3d8
native="${root}/artifacts/diagnostics/wp1312-controller-reconnect-nativepack-v1"
output="${root}/artifacts/diagnostics/wp1312-menu-isolated-hardware-nativepack-v1"
raw="${native}/openmw-wp1312-v1-raw.elf"
linked="${native}/openmw-wp1312-v1-linked.elf"
[[ "$(sha256sum "${raw}" | cut -d' ' -f1)" == beed9ed2f4b0a1396f6a5656fdb435e6f5bbd193ea550fec2e8115927bc649f6 ]]
[[ ! -e "${linked}" && ! -e "${output}" ]]
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${sdk}/ppu/bin/ppu-objdump" "${raw}"
cp "${raw}" "${linked}"
"${sdk}/ppu/bin/ppu-strip" "${linked}"
"${sdk}/bin/sprxlinker" "${linked}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked}"
python3 "${root}/tools/prepare_controller_hardware_wp1312.py" isolate \
    --linked "${linked}" --expected-linked "$(sha256sum "${linked}" | cut -d' ' -f1)" --output "${output}"
isolated="${output}/openmw-wp1312-hardware-linked.elf"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${isolated}"
"${sdk}/bin/make_self_npdrm" "${isolated}" "${output}/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
sha256sum "${raw}" "${linked}" "${isolated}" "${output}/EBOOT.BIN" > "${output}/SHA256SUMS"
python3 "${root}/tools/prepare_controller_hardware_wp1312.py" stage \
    --native-root "${output}" --expected-eboot "$(sha256sum "${output}/EBOOT.BIN" | cut -d' ' -f1)" \
    --host-tools "${host}" --output "${root}/artifacts/diagnostics/wp1312-controller-hardware-menu-save-safe"
