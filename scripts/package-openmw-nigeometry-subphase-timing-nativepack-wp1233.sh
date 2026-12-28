#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1233-nigeometry-subphase-timing-nativepack-v1"
source_elf="${output}/openmw-wp1233-v1-raw.elf"
control_elf="${root}/artifacts/diagnostics/wp1232-osg-conversion-phase-timing-nativepack-v1/openmw-wp1232-v1-raw.elf"
linked_elf="${output}/openmw-wp1233-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="57a69f58089172ccae6f224646f4f39a7ce1ba9393d3c80b94ac00cbbb95dc87"
expected_control_sha256="6b4d23d3837f769d8faf9646680a0f3a1493fcba6537f99fc80b349b30869203"
[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || { printf 'WP1233 linked output exists\n' >&2; exit 1; }
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || { printf 'WP1233 raw drifted\n' >&2; exit 1; }
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || { printf 'WP1233 control drifted\n' >&2; exit 1; }
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280cb0" ]] || { printf 'WP1233 unexpected .opd: %s\n' "${opd_size}" >&2; exit 1; }
marker_dump="$(mktemp /tmp/openmw-wp1233-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in 'geometry_primitive_us=%llu' 'geometry_array_us=%llu' \
  'geometry_drawable_us=%llu' 'loader_us=%llu property_us=%llu' \
  'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' 'OPENMW_PS3_SOFTWARE_CURSOR schema=2'; do
    grep -Fq "${marker}" "${marker_dump}" || { printf 'WP1233 marker missing: %s\n' "${marker}" >&2; exit 1; }
done
if grep -Fq OPENMW_PS3_WP1229_TEXTURE_MISS_PROFILE "${marker_dump}"; then printf 'WP1233 contains retired WP1229 probe\n' >&2; exit 1; fi
if grep -Fq OPENMW_PS3_WP1183 "${marker_dump}"; then printf 'WP1233 contains parked WP1183 diagnostics\n' >&2; exit 1; fi
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${control_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf 'WP1233_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${output}" "${opd_size}"
