#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
: "${PS3DEV:?Pinned clean PS3 packaging toolchain is required}"
: "${PS3_HOST_TOOLS:?Pinned host packaging tools are required}"
source_root="${root}/artifacts/diagnostics/wp1306-nearby-hardware-nativepack-v1"
output="${root}/artifacts/diagnostics/wp1306-menu-isolated-hardware-nativepack-v1"
python3 "${root}/tools/prepare_nearby_hardware_wp1306.py" isolate \
    --linked "${source_root}/openmw-wp1306-v1-linked.elf" \
    --expected-linked 2933e54f1cfae464b872a2084cb149b1d4159a41c288a1b1ae0d5c1ab9f25111 \
    --output "${output}"
linked="${output}/openmw-wp1306-hardware-linked.elf"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked}"
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${linked}"
"${PS3DEV}/bin/make_self_npdrm" "${linked}" "${output}/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
eboot_sha="$(sha256sum "${output}/EBOOT.BIN" | cut -d' ' -f1)"
sha256sum "${linked}" "${output}/EBOOT.BIN" "${output}/boot-isolation.json" > "${output}/SHA256SUMS"
python3 "${root}/tools/prepare_nearby_hardware_wp1306.py" stage \
    --native-root "${output}" --expected-eboot "${eboot_sha}" \
    --host-tools "${PS3_HOST_TOOLS}" \
    --output "${root}/artifacts/diagnostics/wp1306-nearby-hardware-menu-save-safe"
