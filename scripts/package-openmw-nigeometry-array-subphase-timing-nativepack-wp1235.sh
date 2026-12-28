#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1235-nigeometry-array-subphase-timing-nativepack-v1"
source_elf="${output}/openmw-wp1235-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1233-nigeometry-subphase-timing-nativepack-v1/openmw-wp1233-v1-raw.elf"
linked_elf="${output}/openmw-wp1235-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="7fbe72c3c02f8b6efc9241c4b9b7183c97ddb6c3d0b5887e1e0df72b2f546d98"
expected_control_sha256="57a69f58089172ccae6f224646f4f39a7ce1ba9393d3c80b94ac00cbbb95dc87"
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || { printf 'WP1235 linked output exists\n' >&2; exit 1; }
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || { printf 'WP1235 raw drifted\n' >&2; exit 1; }
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || { printf 'WP1235 control drifted\n' >&2; exit 1; }
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280cb0" ]] || { printf 'WP1235 unexpected .opd: %s\n' "${opd_size}" >&2; exit 1; }
marker_dump="$(mktemp /tmp/openmw-wp1235-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in 'array_vertex_us=%llu array_normal_us=%llu' 'vertex_elements=%llu normal_elements=%llu' \
  'geometry_primitive_us=%llu' 'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' \
  'OPENMW_PS3_SOFTWARE_CURSOR schema=2' OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
    grep -Fq "${marker}" "${marker_dump}" || { printf 'WP1235 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
if grep -Fq 'uv_bindings=%u uv_arrays=%u uv_reuses=%u' "${marker_dump}"; then printf 'WP1235 contains rejected WP1234 candidate\n' >&2; exit 1; fi
if grep -Fq OPENMW_PS3_WP1183 "${marker_dump}"; then printf 'WP1235 contains parked WP1183 diagnostics\n' >&2; exit 1; fi
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${control_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1235_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
