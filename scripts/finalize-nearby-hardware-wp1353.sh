#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
sdk=/home/kevums/.local/ps3dev-gcc13-da9c7f75
host=/home/kevums/.local/ps3dev-host-tools-e965e3d8
native="${root}/artifacts/diagnostics/wp1350-uniform-names-nativepack-v1"
output="${root}/artifacts/diagnostics/wp1353-menu-isolated-hardware-nativepack-v1"
linked="${native}/openmw-wp1350-v1-linked.elf"
cd "${root}"
[[ ! -e "${output}" ]]
python3 tools/prepare_nearby_hardware_wp1353.py isolate --linked "${linked}" --output "${output}"
isolated="${output}/openmw-wp1353-hardware-linked.elf"
python3 tools/verify_ps3_linked_elf_import_table.py "${isolated}"
"${sdk}/bin/make_self_npdrm" "${isolated}" "${output}/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
sha256sum "${linked}" "${isolated}" "${output}/EBOOT.BIN" > "${output}/SHA256SUMS"
python3 tools/prepare_nearby_hardware_wp1353.py stage --native-root "${output}" \
    --expected-eboot "$(sha256sum "${output}/EBOOT.BIN" | cut -d' ' -f1)" \
    --host-tools "${host}" --output "${root}/artifacts/diagnostics/wp1353-nearby-hardware-menu-save-safe"
