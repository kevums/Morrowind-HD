#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1219-distant-template-cold-load-timing-nativepack-v2"
source_elf="${output}/openmw-wp1219-v2-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1217-object-chunk-timing-nativepack-v1/openmw-wp1217-v1-raw.elf"
linked_elf="${output}/openmw-wp1219-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="aab007c0da5da336e2809ba22899429e3cb7055312a764c394c4a2e9d6db268a"
expected_control_sha256="54b52cb72ebf46a133a4201309902cc6d70fcba876059d11b855e6dadc72e737"
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || { printf 'WP1219 linked output exists\n' >&2; exit 1; }
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || { printf 'WP1219 raw drifted\n' >&2; exit 1; }
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || { printf 'WP1219 control drifted\n' >&2; exit 1; }
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c38" ]] || { printf 'WP1219 unexpected .opd: %s\n' "${opd_size}" >&2; exit 1; }
marker_dump="$(mktemp /tmp/openmw-wp1219-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in 'OPENMW_PS3_WP1219_DISTANT_TEMPLATE_COLD_LOAD schema=1' \
  'OPENMW_PS3_WP1217_OBJECT_CHUNK_TIMING schema=1' 'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
  OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
  grep -Fq "${marker}" "${marker_dump}" || { printf 'WP1219 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
if grep -Fq OPENMW_PS3_WP1183 "${marker_dump}"; then printf 'WP1219 contains parked WP1183 diagnostics\n' >&2; exit 1; fi
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${control_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1219_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
