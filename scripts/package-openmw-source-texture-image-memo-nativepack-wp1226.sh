#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1226-source-texture-image-memo-nativepack-v1"
source_elf="${output}/openmw-wp1226-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1225-distant-resource-chain-nativepack-v1/openmw-wp1225-v1-raw.elf"
linked_elf="${output}/openmw-wp1226-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="9e214d29bedd39fcc6fa940f692e4c14810686e6aa85eb92a54786367b45bd02"
expected_control_sha256="dc0d758b3672fc655872c5cbd76b7719d753620605a70b4f95a5babcf2e33ab0"
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || { printf 'WP1226 linked output exists\n' >&2; exit 1; }
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || { printf 'WP1226 raw drifted\n' >&2; exit 1; }
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || { printf 'WP1226 control drifted\n' >&2; exit 1; }
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c98" ]] || { printf 'WP1226 unexpected .opd: %s\n' "${opd_size}" >&2; exit 1; }
marker_dump="$(mktemp /tmp/openmw-wp1226-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in 'OPENMW_PS3_WP1226_SOURCE_TEXTURE_MEMO schema=1' \
  'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1' \
  'OPENMW_PS3_WP1224_DISTANT_NIF_LOAD_PHASE schema=1' \
  'OPENMW_PS3_WP1223_SHARE_STATE_ORDER schema=1' \
  'OPENMW_PS3_WP1222_TEMPLATE_OPTIMIZER_PHASE schema=1' \
  'OPENMW_PS3_WP1221_DISTANT_PROGRAM_CACHE schema=1' \
  'OPENMW_PS3_WP1219_DISTANT_TEMPLATE_COLD_LOAD schema=1' \
  'OPENMW_PS3_SOFTWARE_CURSOR schema=2' OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
  grep -Fq "${marker}" "${marker_dump}" || { printf 'WP1226 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
if grep -Fq OPENMW_PS3_WP1183 "${marker_dump}"; then printf 'WP1226 contains parked WP1183 diagnostics\n' >&2; exit 1; fi
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${control_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1226_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
