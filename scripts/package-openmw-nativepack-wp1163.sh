#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"

source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1163-nonfatal-pregame-video-confirmation-nativepack"
linked_elf="${output}/openmw-wp1163-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
case "${output}" in
  "${root}"/artifacts/diagnostics/wp1163-nonfatal-pregame-video-confirmation-nativepack) ;;
  *) printf 'Unsafe WP1163 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || { printf 'WP1163 nativepack exists: %s\n' "${output}" >&2; exit 1; }

expected_raw_sha256="cb87833661667571d28ea8f4c60ca9413dcb2a79ae80fa7003095d4066632e6c"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || {
  printf 'WP1163 raw drift: %s\n' "${actual_raw_sha256}" >&2; exit 1;
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280608" ]] || {
  printf 'WP1163 unsafe .opd size: %s\n' "${opd_size}" >&2; exit 1;
}
symbols="$(${PS3DEV}/ppu/bin/ppu-nm -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1163 image contains TES3MP session symbols\n' >&2; exit 1
fi
if grep -q 'retainNearPosition.*clone' <<<"${symbols}"; then
  printf 'WP1163 image contains unsafe retainNearPosition compiler clone\n' >&2; exit 1
fi

for marker in \
  OPENMW_PS3_INSTALLED_RUNTIME_ROOT \
  /dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt \
  OpenMW-WP1159 \
  'OPENMW_PS3_PREGAME_GATE schema=3 build=1163' \
  'confirm_result=%d confirm_state=%u confirm_resolution=0x%02x' \
  'confirm_state_ok=%u confirm_resolution_match=%u confirm_accepted=%u' \
  'OPENMW_PS3_DURABLE_STAGE schema=8 build=1163' \
  'OPENMW_PS3_DURABLE_EXCEPTION schema=8 build=1163' \
  'OPENMW_PS3_ENGINE_STAGE schema=9 build=1163' \
  'pregame_gate_snapshot=1' \
  OPENMW_PS3_WP1141_ATMOSPHERE_FADE_RELEASE; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1163 marker missing: %s\n' "${marker}" >&2; exit 1;
  }
done
if strings "${source_elf}" | grep -F '/app_home' >/dev/null; then
  printf 'WP1163 image still contains the development-only /app_home root\n' >&2
  exit 1
fi
if strings "${source_elf}" | grep -F \
    '/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt' >/dev/null; then
  printf 'WP1163 image still contains the rejected wp942 destination\n' >&2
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
printf 'WP1163_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
