#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
output="$root/artifacts/diagnostics/wp1412-startup-scripts-isolated-nativepack-v1"
python3 tools/isolate_startup_scripts_wp1412.py --output "$output"
linked="$output/openmw-wp1412-runtime-linked.elf"
python3 tools/verify_ps3_linked_elf_import_table.py "$linked"
/home/kevums/.local/ps3dev-gcc13-da9c7f75/bin/make_self_npdrm \
    "$linked" "$output/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
sha256sum "$linked" "$output/EBOOT.BIN" > "$output/SHA256SUMS"
