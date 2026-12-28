#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean packaging toolchain}"
output="${root}/artifacts/diagnostics/wp1292-menu-upgrade-isolation-nativepack-v1"
[[ ! -e "${output}" ]] || { printf 'WP1292 output already exists\n' >&2; exit 1; }
source_linked="${root}/artifacts/diagnostics/wp1291-main-menu-log-isolation-nativepack-v1/openmw-wp1291-linked.elf"
linked="${output}/openmw-wp1292-linked.elf"
python3 "${root}/tools/patch_menu_upgrade_isolation_wp1292.py" "${source_linked}" "${linked}" \
    --report "${output}/patch-report.json"
[[ "$(sha256sum "${linked}" | cut -d' ' -f1)" == "c05f5d1a4c87de98de27dab46ab21c8841decdd2b8dc29f89c9480a489ac99e3" ]]
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked}"
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${linked}"
"${PS3DEV}/bin/make_self_npdrm" "${linked}" "${output}/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
[[ "$(sha256sum "${output}/EBOOT.BIN" | cut -d' ' -f1)" == "ffb40b48da286ea4f747df4b785e936929cf8cf6b71cc83fe14700116f064072" ]]
sha256sum "${source_linked}" "${linked}" "${output}/EBOOT.BIN" > "${output}/SHA256SUMS"
