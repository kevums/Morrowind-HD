#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
sdk=/home/kevums/.local/ps3dev-gcc13-da9c7f75
native="${root}/artifacts/diagnostics/wp1356-osk-focus-nativepack-v1"
output="${root}/artifacts/diagnostics/wp1356-osk-isolated-nativepack-v1"
cd "${root}"
export OPENMW_PS3_WP1316_OUTPUT_ROOT="${native}"
export OPENMW_PS3_WP1316_RAW_NAME=openmw-wp1356-v1-raw.elf
raw_hash="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["raw_sha256"])' "${native}/candidate-identity.json")"
bash scripts/finalize-native-particles-wp1316.sh "${raw_hash}"
python3 tools/prepare_osk_runtime_wp1356.py isolate --output "${output}"
isolated="${output}/openmw-wp1356-isolated-linked.elf"
python3 tools/verify_ps3_linked_elf_import_table.py "${isolated}"
"${sdk}/bin/make_self_npdrm" "${isolated}" "${output}/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
sha256sum "${isolated}" "${output}/EBOOT.BIN" > "${output}/SHA256SUMS"
python3 tools/prepare_osk_runtime_wp1356.py stage --isolated-native "${output}" \
    --output "${root}/artifacts/diagnostics/wp1356-osk-menu-runtime-source-v1"
