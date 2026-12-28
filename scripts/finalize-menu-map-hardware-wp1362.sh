#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
sdk=/home/kevums/.local/ps3dev-gcc13-da9c7f75
host=/home/kevums/.local/ps3dev-host-tools-e965e3d8
output="${root}/artifacts/diagnostics/wp1362-menu-map-isolated-nativepack-v1"
audit="${root}/reports/renderer/wp1362-native-audit.json"
cd "${root}"
[[ ! -e "${output}" ]]
python3 tools/prepare_menu_map_hardware_wp1362.py isolate --native-audit "${audit}" --output "${output}"
isolated="${output}/openmw-wp1362-hardware-linked.elf"
python3 tools/verify_ps3_linked_elf_import_table.py "${isolated}"
"${sdk}/bin/make_self_npdrm" "${isolated}" "${output}/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
sha256sum "${isolated}" "${output}/EBOOT.BIN" > "${output}/SHA256SUMS"
python3 tools/prepare_menu_map_hardware_wp1362.py stage --native-audit "${audit}" --isolated-native "${output}" \
    --host-tools "${host}" --output "${root}/artifacts/diagnostics/wp1362-menu-map-hardware"
python3 tools/verify_hardware_isolation_wp1362.py --output reports/renderer/wp1362-isolation-recheck.json
