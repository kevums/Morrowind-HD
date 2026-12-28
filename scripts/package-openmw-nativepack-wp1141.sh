#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the raw Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the patched GCC 13 PS3 toolchain root}"
source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
output="${root}/artifacts/diagnostics/wp1141-atmosphere-fade-release-nativepack-v1"
linked_elf="${output}/openmw-wp1141-v1-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
case "${output}" in
  "${root}"/artifacts/diagnostics/wp1141-atmosphere-fade-release-nativepack-v1) ;;
  *) printf 'Unsafe WP1141 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || { printf 'WP1141 nativepack exists: %s\n' "${output}" >&2; exit 1; }

expected_raw_sha256="e3ad5ae64e4b1c9bafd81e6f190d108bc0ac3e2b328f0613185f6077c2d792aa"
actual_raw_sha256="$(sha256sum "${source_elf}" | cut -d' ' -f1)"
[[ "${actual_raw_sha256}" == "${expected_raw_sha256}" ]] || {
  printf 'WP1141 raw drift: %s\n' "${actual_raw_sha256}" >&2; exit 1;
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "2805d8" ]] || {
  printf 'WP1141 unsafe .opd size: %s\n' "${opd_size}" >&2; exit 1;
}
symbols="$(${PS3DEV}/ppu/bin/ppu-nm -C "${source_elf}")"
if grep -q 'OpenMWPS3::Tes3mp' <<<"${symbols}"; then
  printf 'WP1141 image contains TES3MP session symbols\n' >&2; exit 1
fi
if grep -q 'retainNearPosition.*clone' <<<"${symbols}"; then
  printf 'WP1141 image contains unsafe retainNearPosition compiler clone\n' >&2; exit 1
fi
grep -Fq 'OpenMWPS3::OSG::writeTextureNative' <<<"${symbols}" || {
  printf 'WP1141 native compressed-texture lowering symbol missing\n' >&2; exit 1;
}
for marker in OPENMW_PS3_WP1128_TARGET_TREE_INSERT \
  OPENMW_PS3_WP1128_TARGET_TREE_REJECTION \
  OPENMW_PS3_WP1128_TARGET_TREE_SUBMISSION \
  OPENMW_PS3_WP1134_TERRAIN_BLEND_THIRD_PROGRAM_CONFIG \
  wp1134-terrain-blend-third-exact.enabled \
  wp1134-terrain-blend-third-write-normals.enabled \
  OPENMW_PS3_WP1138_CLOUD_MANUAL_COMPOSITE \
  wp1138-cloud-manual-composite.enabled \
  OPENMW_PS3_WP1141_ATMOSPHERE_FADE_RELEASE; do
  strings "${source_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1141 marker missing: %s\n' "${marker}" >&2; exit 1;
  }
done
if strings "${source_elf}" | grep -F 'wp1139-atmosphere-manual-fade.enabled' >/dev/null; then
  printf 'WP1141 release image still contains the WP1139 enable sentinel\n' >&2; exit 1
fi
if strings "${source_elf}" | grep -F 'OPENMW_PS3_WP1140_ATMOSPHERE_FADE_RELEASE' >/dev/null; then
  printf 'WP1141 release image still contains the rejected WP1140 marker\n' >&2; exit 1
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
printf 'WP1141_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
