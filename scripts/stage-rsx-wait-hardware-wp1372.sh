#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
sdk=/home/kevums/.local/ps3dev-gcc13-da9c7f75
host=/home/kevums/.local/ps3dev-host-tools-e965e3d8
native="$root/artifacts/diagnostics/wp1372-rsx-wait-nativepack-v1"
output="$root/artifacts/diagnostics/wp1372-rsx-wait-isolated-nativepack-v1"
audit="$root/reports/renderer/wp1372-rsx-wait-native-audit-v1.json"
python3 tools/prepare_rsx_wait_hardware_wp1372.py isolate \
    --native-root "$native" --native-audit "$audit" --output "$output"
isolated="$output/openmw-wp1372-hardware-linked.elf"
python3 tools/verify_ps3_linked_elf_import_table.py "$isolated"
"$sdk/bin/make_self_npdrm" "$isolated" "$output/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
sha256sum "$isolated" "$output/EBOOT.BIN" > "$output/SHA256SUMS"
python3 tools/prepare_rsx_wait_hardware_wp1372.py stage \
    --native-root "$native" --native-audit "$audit" --isolated-native "$output" \
    --host-tools "$host" --output "$root/artifacts/diagnostics/wp1372-rsx-wait-hardware-v1"
