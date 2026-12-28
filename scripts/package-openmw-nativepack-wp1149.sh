#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"

source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1149-durable-engine-trace-nativepack-v1"
linked_elf="${output}/openmw-wp1149-v1-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
case "${output}" in
  "${root}"/artifacts/diagnostics/wp1149-durable-engine-trace-nativepack-v1) ;;
  *) printf 'Unsafe WP1149 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || { printf 'WP1149 nativepack exists: %s\n' "${output}" >&2; exit 1; }

expected_raw_sha256="d44ccfa4132896e431ac6a5327ac792c1c6098ebfed32d438c37c9251482338a"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || {
  printf 'WP1149 raw drift: %s\n' "${actual_raw_sha256}" >&2; exit 1;
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280608" ]] || {
  printf 'WP1149 unsafe .opd size: %s\n' "${opd_size}" >&2; exit 1;
}
symbols="$(${PS3DEV}/ppu/bin/ppu-nm -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1149 image contains TES3MP session symbols\n' >&2; exit 1
fi
if grep -q 'retainNearPosition.*clone' <<<"${symbols}"; then
  printf 'WP1149 image contains unsafe retainNearPosition compiler clone\n' >&2; exit 1
fi

for marker in \
  OPENMW_PS3_INSTALLED_RUNTIME_ROOT \
  OPENMW_PS3_SETTINGS_PATH \
  /dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt \
  /dev_hdd0/game/OMWP00010/USRDIR/openmw/defaults.bin \
  OpenMW-WP1149 \
  'OPENMW_PS3_DURABLE_STAGE schema=1 build=1149' \
  'OPENMW_PS3_DURABLE_EXCEPTION schema=1 build=1149' \
  'Could not open settings file through the PS3 C runtime' \
  OPENMW_PS3_WP1141_ATMOSPHERE_FADE_RELEASE; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1149 marker missing: %s\n' "${marker}" >&2; exit 1;
  }
done
if strings "${source_elf}" | grep -F '/app_home' >/dev/null; then
  printf 'WP1149 image still contains the development-only /app_home root\n' >&2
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
printf 'WP1149_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
