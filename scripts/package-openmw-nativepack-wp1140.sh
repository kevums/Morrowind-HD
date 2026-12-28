#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"
source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1140-atmosphere-fade-release-nativepack-v1"
linked_elf="${output}/openmw-wp1140-v1-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
case "${output}" in
  "${root}"/artifacts/diagnostics/wp1140-atmosphere-fade-release-nativepack-v1) ;;
  *) printf 'Unsafe WP1140 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || { printf 'WP1140 nativepack exists: %s\n' "${output}" >&2; exit 1; }

expected_raw_sha256="b77a04ab9cf4a5167885bc520321cbf51be86d1246150317cd071c83012a0bdf"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || {
  printf 'WP1140 raw drift: %s\n' "${actual_raw_sha256}" >&2; exit 1;
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "2805d8" ]] || {
  printf 'WP1140 unsafe .opd size: %s\n' "${opd_size}" >&2; exit 1;
}
symbols="$(${PS3DEV}/ppu/bin/ppu-nm -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1140 image contains TES3MP session symbols\n' >&2; exit 1
fi
if grep -q 'retainNearPosition.*clone' <<<"${symbols}"; then
  printf 'WP1140 image contains unsafe retainNearPosition compiler clone\n' >&2; exit 1
fi
grep -Fq 'OpenMWPS3::OSG::writeTextureNative' <<<"${symbols}" || {
  printf 'WP1140 native compressed-texture lowering symbol missing\n' >&2; exit 1;
}
for marker in OPENMW_PS3_WP1128_TARGET_TREE_INSERT \
  OPENMW_PS3_WP1128_TARGET_TREE_REJECTION \
  OPENMW_PS3_WP1128_TARGET_TREE_SUBMISSION \
  OPENMW_PS3_WP1134_TERRAIN_BLEND_THIRD_PROGRAM_CONFIG \
  wp1134-terrain-blend-third-exact.enabled \
  wp1134-terrain-blend-third-write-normals.enabled \
  OPENMW_PS3_WP1138_CLOUD_MANUAL_COMPOSITE \
  wp1138-cloud-manual-composite.enabled \
  OPENMW_PS3_WP1140_ATMOSPHERE_FADE_RELEASE; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1140 marker missing: %s\n' "${marker}" >&2; exit 1;
  }
done
if strings "${source_elf}" | grep -F 'wp1139-atmosphere-manual-fade.enabled' >/dev/null; then
  printf 'WP1140 release image still contains the WP1139 enable sentinel\n' >&2; exit 1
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
printf 'WP1140_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
