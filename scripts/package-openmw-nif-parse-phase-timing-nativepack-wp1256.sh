#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
package_label="${OPENMW_PS3_WP1256_PACKAGE_LABEL:-WP1256}"
output="${OPENMW_PS3_WP1256_PACKAGE_OUTPUT:-${root}/artifacts/diagnostics/wp1256-nif-parse-phase-timing-nativepack-v1}"
source_elf="${output}/${OPENMW_PS3_WP1256_PACKAGE_RAW_NAME:-openmw-wp1256-v1-raw.elf}"
control_elf="${OPENMW_PS3_WP1256_PACKAGE_CONTROL_ELF:-${root}/artifacts/diagnostics/wp1255-direct-prebuffer-hash-nativepack-v1/openmw-wp1255-v1-raw.elf}"
linked_elf="${output}/${OPENMW_PS3_WP1256_PACKAGE_LINKED_NAME:-openmw-wp1256-linked.elf}"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_raw_sha256="${OPENMW_PS3_WP1256_PACKAGE_RAW_SHA256:-9fa1996ba8798baa50838fac97dc8da17b030265bb21bed2f9d2aacb70b460f9}"
expected_control_sha256="${OPENMW_PS3_WP1256_PACKAGE_CONTROL_SHA256:-53ed010603369a84e8ee196f146841241c28375d2ecfc1379c31ce2cc7b02f00}"
extra_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA_MARKER:-}"
extra2_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA2_MARKER:-}"
extra3_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA3_MARKER:-}"
extra4_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA4_MARKER:-}"
extra5_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA5_MARKER:-}"
extra6_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA6_MARKER:-}"
extra7_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA7_MARKER:-}"
extra8_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA8_MARKER:-}"
extra9_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA9_MARKER:-}"
extra10_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA10_MARKER:-}"
extra11_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA11_MARKER:-}"
extra12_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA12_MARKER:-}"
extra13_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA13_MARKER:-}"
extra14_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA14_MARKER:-}"
extra15_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA15_MARKER:-}"
extra16_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA16_MARKER:-}"
extra17_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA17_MARKER:-}"
extra18_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA18_MARKER:-}"
extra19_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA19_MARKER:-}"
extra20_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA20_MARKER:-}"
extra21_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA21_MARKER:-}"
extra22_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA22_MARKER:-}"
extra23_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA23_MARKER:-}"
extra24_marker="${OPENMW_PS3_WP1256_PACKAGE_EXTRA24_MARKER:-}"
expected_opd_size="${OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE:-280e48}"

[[ ! -e "${linked_elf}" && ! -e "${eboot}" ]] || {
    printf '%s linked output already exists\n' "${package_label}" >&2
    exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
    printf '%s raw image drifted\n' "${package_label}" >&2
    exit 1
}
[[ "$(sha256sum "${control_elf}" | cut -d' ' -f1)" == "${expected_control_sha256}" ]] || {
    printf '%s control image drifted\n' "${package_label}" >&2
    exit 1
}
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${source_elf}" | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "${expected_opd_size}" ]] || {
    printf '%s unexpected .opd: %s\n' "${package_label}" "${opd_size}" >&2
    exit 1
}
marker_dump="$(mktemp /tmp/openmw-wp1256-strings.XXXXXX)"
trap 'rm -f "${marker_dump}"' EXIT
strings "${source_elf}" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1256_NIF_PARSE_PHASE schema=1' \
    'direct_prebuffer_hash=%u' \
    'OPENMW_PS3_WP1254_SHARED_BSA_DDS_ROUTE schema=1' \
    'OPENMW_PS3_WP1254_SHARED_BSA_NIF_ROUTE schema=1' \
    'OPENMW_PS3_WP1254_SHARED_READER schema=1' \
    'OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN schema=1' \
    'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
    'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' \
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    OPENMW_PS3_SOFTWARE_CURSOR_DRAW; do
    grep -Fq "${marker}" "${marker_dump}" || {
        printf 'WP1256 marker missing: %s\n' "${marker}" >&2
        exit 1
    }
done
if [[ -n "${extra_marker}" ]]; then
    grep -Fq "${extra_marker}" "${marker_dump}" || {
        printf '%s extra marker missing: %s\n' "${package_label}" "${extra_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra2_marker}" ]]; then
    grep -Fq "${extra2_marker}" "${marker_dump}" || {
        printf '%s second extra marker missing: %s\n' "${package_label}" "${extra2_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra3_marker}" ]]; then
    grep -Fq "${extra3_marker}" "${marker_dump}" || {
        printf '%s third extra marker missing: %s\n' "${package_label}" "${extra3_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra4_marker}" ]]; then
    grep -Fq "${extra4_marker}" "${marker_dump}" || {
        printf '%s fourth extra marker missing: %s\n' "${package_label}" "${extra4_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra5_marker}" ]]; then
    grep -Fq "${extra5_marker}" "${marker_dump}" || {
        printf '%s fifth extra marker missing: %s\n' "${package_label}" "${extra5_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra6_marker}" ]]; then
    grep -Fq "${extra6_marker}" "${marker_dump}" || {
        printf '%s sixth extra marker missing: %s\n' "${package_label}" "${extra6_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra7_marker}" ]]; then
    grep -Fq "${extra7_marker}" "${marker_dump}" || {
        printf '%s seventh extra marker missing: %s\n' "${package_label}" "${extra7_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra8_marker}" ]]; then
    grep -Fq "${extra8_marker}" "${marker_dump}" || {
        printf '%s eighth extra marker missing: %s\n' "${package_label}" "${extra8_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra9_marker}" ]]; then
    grep -Fq "${extra9_marker}" "${marker_dump}" || {
        printf '%s ninth extra marker missing: %s\n' "${package_label}" "${extra9_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra10_marker}" ]]; then
    grep -Fq "${extra10_marker}" "${marker_dump}" || {
        printf '%s tenth extra marker missing: %s\n' "${package_label}" "${extra10_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra11_marker}" ]]; then
    grep -Fq "${extra11_marker}" "${marker_dump}" || {
        printf '%s eleventh extra marker missing: %s\n' "${package_label}" "${extra11_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra12_marker}" ]]; then
    grep -Fq "${extra12_marker}" "${marker_dump}" || {
        printf '%s twelfth extra marker missing: %s\n' "${package_label}" "${extra12_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra13_marker}" ]]; then
    grep -Fq "${extra13_marker}" "${marker_dump}" || {
        printf '%s thirteenth extra marker missing: %s\n' "${package_label}" "${extra13_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra14_marker}" ]]; then
    grep -Fq "${extra14_marker}" "${marker_dump}" || {
        printf '%s fourteenth extra marker missing: %s\n' "${package_label}" "${extra14_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra15_marker}" ]]; then
    grep -Fq "${extra15_marker}" "${marker_dump}" || {
        printf '%s fifteenth extra marker missing: %s\n' "${package_label}" "${extra15_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra16_marker}" ]]; then
    grep -Fq "${extra16_marker}" "${marker_dump}" || {
        printf '%s sixteenth extra marker missing: %s\n' "${package_label}" "${extra16_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra17_marker}" ]]; then
    grep -Fq "${extra17_marker}" "${marker_dump}" || {
        printf '%s seventeenth extra marker missing: %s\n' "${package_label}" "${extra17_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra18_marker}" ]]; then
    grep -Fq "${extra18_marker}" "${marker_dump}" || {
        printf '%s eighteenth extra marker missing: %s\n' "${package_label}" "${extra18_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra19_marker}" ]]; then
    grep -Fq "${extra19_marker}" "${marker_dump}" || {
        printf '%s nineteenth extra marker missing: %s\n' "${package_label}" "${extra19_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra20_marker}" ]]; then
    grep -Fq "${extra20_marker}" "${marker_dump}" || {
        printf '%s twentieth extra marker missing: %s\n' "${package_label}" "${extra20_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra21_marker}" ]]; then
    grep -Fq "${extra21_marker}" "${marker_dump}" || {
        printf '%s twenty-first extra marker missing: %s\n' "${package_label}" "${extra21_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra22_marker}" ]]; then
    grep -Fq "${extra22_marker}" "${marker_dump}" || {
        printf '%s twenty-second extra marker missing: %s\n' "${package_label}" "${extra22_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra23_marker}" ]]; then
    grep -Fq "${extra23_marker}" "${marker_dump}" || {
        printf '%s twenty-third extra marker missing: %s\n' "${package_label}" "${extra23_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra24_marker}" ]]; then
    grep -Fq "${extra24_marker}" "${marker_dump}" || {
        printf '%s twenty-fourth extra marker missing: %s\n' "${package_label}" "${extra24_marker}" >&2
        exit 1
    }
fi
for retired in OPENMW_PS3_WP1227_NIF_FACTORY_LOOKUP OPENMW_PS3_WP1249_TEXTURE_PIPELINE \
    property_kind_us= node_setup_us= node_metadata_us= record_index_route= \
    bound_texture_profile= lazy_composite= composite_updaters= OPENMW_PS3_WP1183; do
    if grep -Fq "${retired}" "${marker_dump}"; then
        printf '%s contains retired probe: %s\n' "${package_label}" "${retired}" >&2
        exit 1
    fi
done

python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${source_elf}"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${control_elf}" "${linked_elf}" "${eboot}" > "${output}/SHA256SUMS"
printf '%s_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' "${package_label}" "${output}" "${opd_size}"
