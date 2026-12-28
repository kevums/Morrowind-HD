#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1231-small-nif-prebuffer-nativepack-v1"
source_elf="${output}/openmw-wp1231-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1230-constrained-stream-bulk-read-nativepack-v1/openmw-wp1230-v1-raw.elf"
linked_elf="${output}/openmw-wp1231-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="b58fb8a195169eb79b697d5ca1d630c3bc4590dc1c4f4fd434b52c0233d7a7e0"
expected_control_sha256="8efd6d2171dddb625dddde5b8aaca7e0f43925a0e4b897bf2c0362ef48cbc16c"
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || { printf 'WP1231 linked output exists\n' >&2; exit 1; }
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || { printf 'WP1231 raw drifted\n' >&2; exit 1; }
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || { printf 'WP1231 control drifted\n' >&2; exit 1; }
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c80" ]] || { printf 'WP1231 unexpected .opd: %s\n' "${opd_size}" >&2; exit 1; }
marker_dump="$(mktemp /tmp/openmw-wp1231-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in 'prebuffer_bytes=%u' \
  'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' \
  'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1' \
  'OPENMW_PS3_WP1223_SHARE_STATE_ORDER schema=1' \
  'OPENMW_PS3_WP1219_DISTANT_TEMPLATE_COLD_LOAD schema=1' \
  'OPENMW_PS3_SOFTWARE_CURSOR schema=2' OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
    grep -Fq "${marker}" "${marker_dump}" || { printf 'WP1231 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
if grep -Fq OPENMW_PS3_WP1229_TEXTURE_MISS_PROFILE "${marker_dump}"; then printf 'WP1231 contains retired WP1229 probe\n' >&2; exit 1; fi
if grep -Fq OPENMW_PS3_WP1183 "${marker_dump}"; then printf 'WP1231 contains parked WP1183 diagnostics\n' >&2; exit 1; fi
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${control_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1231_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
