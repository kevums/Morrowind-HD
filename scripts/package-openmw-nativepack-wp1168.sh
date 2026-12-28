#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"

source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1168-ui-resource-reservation-nativepack"
linked_elf="${output}/openmw-wp1168-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
case "${output}" in
  "${root}"/artifacts/diagnostics/wp1168-ui-resource-reservation-nativepack) ;;
  *) printf 'Unsafe WP1168 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || { printf 'WP1168 nativepack exists: %s\n' "${output}" >&2; exit 1; }

expected_raw_sha256="b6ac5c70a123363ba34e465626cb109985e77c0144eadf3a21889db7eb83be4a"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || {
  printf 'WP1168 raw drift: %s\n' "${actual_raw_sha256}" >&2; exit 1;
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280668" ]] || {
  printf 'WP1168 unsafe .opd size: %s\n' "${opd_size}" >&2; exit 1;
}
symbols="$(${PS3DEV}/ppu/bin/ppu-nm -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1168 image contains TES3MP session symbols\n' >&2; exit 1
fi
if grep -q 'retainNearPosition.*clone' <<<"${symbols}"; then
  printf 'WP1168 image contains unsafe retainNearPosition compiler clone\n' >&2; exit 1
fi

for marker in \
  'OPENMW_PS3_WP1168_UI_RESOURCE_RESERVATION schema=1' \
  '/dev_hdd0/tmp/openmw_ps3_wp1168_ui_resource.txt' \
  'backend reason' \
  'OpenMW-WP1159' \
  'OPENMW_PS3_PREGAME_GATE schema=3 build=1163' \
  'OPENMW_PS3_DURABLE_EXCEPTION schema=8 build=1163'; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1168 marker missing: %s\n' "${marker}" >&2; exit 1;
  }
done
if strings "${source_elf}" | grep -F '/app_home' >/dev/null; then
  printf 'WP1168 image contains the development-only /app_home root\n' >&2
  exit 1
fi

python3 "${root}/tools/verify_ps3_inline_savres.py" \
  --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
mkdir -p "${output}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1168_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
