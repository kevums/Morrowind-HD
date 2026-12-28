#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"
source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1125-near-mixed-detail-priority-nativepack-v1"
linked_elf="${output}/openmw-wp1125-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
case "${output}" in
  "${root}"/artifacts/diagnostics/wp1125-near-mixed-detail-priority-nativepack-v1) ;;
  *) printf 'Unsafe WP1125 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || { printf 'WP1125 nativepack exists: %s\n' "${output}" >&2; exit 1; }
expected_raw_sha256="1596e7f58b0cf02f5ed90a3a5fd36a1c2f2da0957c07841a129f4f7d6687b4f1"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || { printf 'WP1125 raw drift: %s\n' "${actual_raw_sha256}" >&2; exit 1; }
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280578" ]] || { printf 'WP1125 unsafe .opd size: %s\n' "${opd_size}" >&2; exit 1; }
symbols="$(${PS3DEV}/ppu/bin/ppu-nm -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1125 image contains TES3MP session symbols\n' >&2; exit 1
fi
if grep -q 'retainNearPosition.*clone' <<<"${symbols}"; then
  printf 'WP1125 image contains unsafe retainNearPosition compiler clone\n' >&2; exit 1
fi
for marker in OPENMW_PS3_WP1111_ATMOSPHERE_LATE_REASSERT \
  OPENMW_PS3_WP1112_BOUNDED_TERRAIN_RING \
  OPENMW_PS3_WP1113_BOUNDED_SIMPLE_WATER \
  OPENMW_PS3_WP1114_STATIONARY_LOCAL_SETTLING \
  OPENMW_PS3_WP1120_DISTANT_GROUND_COVER_TIER \
  OPENMW_PS3_WP1121_WIDE_EXTERIOR_VIEW \
  OPENMW_PS3_WP1125_NEAR_MIXED_DETAIL_PRIORITY; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || { printf 'WP1125 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1123_CLEAR_BACKGROUND_PROBE' >/dev/null; then
  printf 'WP1125 image contains rejected WP1123 clear-color diagnostic\n' >&2; exit 1
fi
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
mkdir -p "${output}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1125_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
