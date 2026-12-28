#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"
source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1128-tree-native-submission-nativepack-v2"
linked_elf="${output}/openmw-wp1128-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
case "${output}" in
  "${root}"/artifacts/diagnostics/wp1128-tree-native-submission-nativepack-v2) ;;
  *) printf 'Unsafe WP1128 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || { printf 'WP1128 nativepack exists: %s\n' "${output}" >&2; exit 1; }
expected_raw_sha256="82e2b2229eab323f83d001bb8c72e633d20a3bf1286a9efbc28dab10a0d8f20f"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || { printf 'WP1128 raw drift: %s\n' "${actual_raw_sha256}" >&2; exit 1; }
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280578" ]] || { printf 'WP1128 unsafe .opd size: %s\n' "${opd_size}" >&2; exit 1; }
symbols="$(${PS3DEV}/ppu/bin/ppu-nm -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1128 image contains TES3MP session symbols\n' >&2; exit 1
fi
if grep -q 'retainNearPosition.*clone' <<<"${symbols}"; then
  printf 'WP1128 image contains unsafe retainNearPosition compiler clone\n' >&2; exit 1
fi
for marker in OPENMW_PS3_WP1111_ATMOSPHERE_LATE_REASSERT \
  OPENMW_PS3_WP1112_BOUNDED_TERRAIN_RING \
  OPENMW_PS3_WP1113_BOUNDED_SIMPLE_WATER \
  OPENMW_PS3_WP1114_STATIONARY_LOCAL_SETTLING \
  OPENMW_PS3_WP1120_DISTANT_GROUND_COVER_TIER \
  OPENMW_PS3_WP1121_WIDE_EXTERIOR_VIEW \
  OPENMW_PS3_WP1125_NEAR_MIXED_DETAIL_PRIORITY \
  OPENMW_PS3_WP1127_CAMERA_VISIBLE_FAR_REBALANCE \
  OPENMW_PS3_WP1128_TARGET_TREE_INSERT \
  OPENMW_PS3_WP1128_TARGET_TREE_REJECTION \
  OPENMW_PS3_WP1128_TARGET_TREE_SUBMISSION; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || { printf 'WP1128 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1123_CLEAR_BACKGROUND_PROBE' >/dev/null; then
  printf 'WP1128 image contains rejected WP1123 clear-color diagnostic\n' >&2; exit 1
fi
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
mkdir -p "${output}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1128_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
