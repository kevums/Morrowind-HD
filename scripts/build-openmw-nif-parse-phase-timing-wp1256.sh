#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
output_root="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1256-nif-parse-phase-timing-nativepack-v1}"
raw_name="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1256-v1-raw.elf}"
extra_apply_script="${OPENMW_PS3_WP1256_EXTRA_APPLY_SCRIPT:-}"
extra_patch="${OPENMW_PS3_WP1256_EXTRA_PATCH:-}"
extra_marker="${OPENMW_PS3_WP1256_EXTRA_MARKER:-}"
extra2_apply_script="${OPENMW_PS3_WP1256_EXTRA2_APPLY_SCRIPT:-}"
extra2_patch="${OPENMW_PS3_WP1256_EXTRA2_PATCH:-}"
extra2_marker="${OPENMW_PS3_WP1256_EXTRA2_MARKER:-}"
extra3_apply_script="${OPENMW_PS3_WP1256_EXTRA3_APPLY_SCRIPT:-}"
extra3_patch="${OPENMW_PS3_WP1256_EXTRA3_PATCH:-}"
extra3_marker="${OPENMW_PS3_WP1256_EXTRA3_MARKER:-}"
extra4_apply_script="${OPENMW_PS3_WP1256_EXTRA4_APPLY_SCRIPT:-}"
extra4_patch="${OPENMW_PS3_WP1256_EXTRA4_PATCH:-}"
extra4_marker="${OPENMW_PS3_WP1256_EXTRA4_MARKER:-}"
extra5_apply_script="${OPENMW_PS3_WP1256_EXTRA5_APPLY_SCRIPT:-}"
extra5_patch="${OPENMW_PS3_WP1256_EXTRA5_PATCH:-}"
extra5_marker="${OPENMW_PS3_WP1256_EXTRA5_MARKER:-}"
extra6_apply_script="${OPENMW_PS3_WP1256_EXTRA6_APPLY_SCRIPT:-}"
extra6_patch="${OPENMW_PS3_WP1256_EXTRA6_PATCH:-}"
extra6_marker="${OPENMW_PS3_WP1256_EXTRA6_MARKER:-}"
extra7_apply_script="${OPENMW_PS3_WP1256_EXTRA7_APPLY_SCRIPT:-}"
extra7_patch="${OPENMW_PS3_WP1256_EXTRA7_PATCH:-}"
extra7_marker="${OPENMW_PS3_WP1256_EXTRA7_MARKER:-}"
extra8_apply_script="${OPENMW_PS3_WP1256_EXTRA8_APPLY_SCRIPT:-}"
extra8_patch="${OPENMW_PS3_WP1256_EXTRA8_PATCH:-}"
extra8_marker="${OPENMW_PS3_WP1256_EXTRA8_MARKER:-}"
extra9_apply_script="${OPENMW_PS3_WP1256_EXTRA9_APPLY_SCRIPT:-}"
extra9_patch="${OPENMW_PS3_WP1256_EXTRA9_PATCH:-}"
extra9_marker="${OPENMW_PS3_WP1256_EXTRA9_MARKER:-}"
extra10_apply_script="${OPENMW_PS3_WP1256_EXTRA10_APPLY_SCRIPT:-}"
extra10_patch="${OPENMW_PS3_WP1256_EXTRA10_PATCH:-}"
extra10_marker="${OPENMW_PS3_WP1256_EXTRA10_MARKER:-}"
extra11_apply_script="${OPENMW_PS3_WP1256_EXTRA11_APPLY_SCRIPT:-}"
extra11_patch="${OPENMW_PS3_WP1256_EXTRA11_PATCH:-}"
extra11_marker="${OPENMW_PS3_WP1256_EXTRA11_MARKER:-}"
extra12_apply_script="${OPENMW_PS3_WP1256_EXTRA12_APPLY_SCRIPT:-}"
extra12_patch="${OPENMW_PS3_WP1256_EXTRA12_PATCH:-}"
extra12_marker="${OPENMW_PS3_WP1256_EXTRA12_MARKER:-}"
extra13_apply_script="${OPENMW_PS3_WP1256_EXTRA13_APPLY_SCRIPT:-}"
extra13_patch="${OPENMW_PS3_WP1256_EXTRA13_PATCH:-}"
extra13_marker="${OPENMW_PS3_WP1256_EXTRA13_MARKER:-}"
extra14_apply_script="${OPENMW_PS3_WP1256_EXTRA14_APPLY_SCRIPT:-}"
extra14_patch="${OPENMW_PS3_WP1256_EXTRA14_PATCH:-}"
extra14_marker="${OPENMW_PS3_WP1256_EXTRA14_MARKER:-}"
extra15_apply_script="${OPENMW_PS3_WP1256_EXTRA15_APPLY_SCRIPT:-}"
extra15_patch="${OPENMW_PS3_WP1256_EXTRA15_PATCH:-}"
extra15_marker="${OPENMW_PS3_WP1256_EXTRA15_MARKER:-}"
extra16_apply_script="${OPENMW_PS3_WP1256_EXTRA16_APPLY_SCRIPT:-}"
extra16_patch="${OPENMW_PS3_WP1256_EXTRA16_PATCH:-}"
extra16_marker="${OPENMW_PS3_WP1256_EXTRA16_MARKER:-}"
extra17_apply_script="${OPENMW_PS3_WP1256_EXTRA17_APPLY_SCRIPT:-}"
extra17_patch="${OPENMW_PS3_WP1256_EXTRA17_PATCH:-}"
extra17_marker="${OPENMW_PS3_WP1256_EXTRA17_MARKER:-}"
extra18_apply_script="${OPENMW_PS3_WP1256_EXTRA18_APPLY_SCRIPT:-}"
extra18_patch="${OPENMW_PS3_WP1256_EXTRA18_PATCH:-}"
extra18_marker="${OPENMW_PS3_WP1256_EXTRA18_MARKER:-}"
extra19_apply_script="${OPENMW_PS3_WP1256_EXTRA19_APPLY_SCRIPT:-}"
extra19_patch="${OPENMW_PS3_WP1256_EXTRA19_PATCH:-}"
extra19_marker="${OPENMW_PS3_WP1256_EXTRA19_MARKER:-}"
extra20_apply_script="${OPENMW_PS3_WP1256_EXTRA20_APPLY_SCRIPT:-}"
extra20_patch="${OPENMW_PS3_WP1256_EXTRA20_PATCH:-}"
extra20_marker="${OPENMW_PS3_WP1256_EXTRA20_MARKER:-}"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
backup_root="$(mktemp -d /tmp/openmw-wp1256-parked.XXXXXX)"
wp1253_applied=0
wp1254_applied=0
wp1254_timing_applied=0
wp1255_applied=0
wp1255_timing_applied=0
wp1256_applied=0
extra_applied=0
extra2_applied=0
extra3_applied=0
extra4_applied=0
extra5_applied=0
extra6_applied=0
extra7_applied=0
extra8_applied=0
extra9_applied=0
extra10_applied=0
extra11_applied=0
extra12_applied=0
extra13_applied=0
extra14_applied=0
extra15_applied=0
extra16_applied=0
extra17_applied=0
extra18_applied=0
extra19_applied=0
extra20_applied=0
wp1228_applied=0
wp1250_applied=0
marker_dump=""
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"

restore_build_source() {
    if [[ "${extra20_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra20_patch}"
    fi
    if [[ "${extra19_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra19_patch}"
    fi
    if [[ "${extra18_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra18_patch}"
    fi
    if [[ "${extra17_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra17_patch}"
    fi
    if [[ "${extra16_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra16_patch}"
    fi
    if [[ "${extra15_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra15_patch}"
    fi
    if [[ "${extra14_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra14_patch}"
    fi
    if [[ "${extra13_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra13_patch}"
    fi
    if [[ "${extra12_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra12_patch}"
    fi
    if [[ "${extra11_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra11_patch}"
    fi
    if [[ "${extra10_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra10_patch}"
    fi
    if [[ "${extra9_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra9_patch}"
    fi
    if [[ "${extra8_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra8_patch}"
    fi
    if [[ "${extra7_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra7_patch}"
    fi
    if [[ "${extra6_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra6_patch}"
    fi
    if [[ "${extra5_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra5_patch}"
    fi
    if [[ "${extra4_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra4_patch}"
    fi
    if [[ "${extra3_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra3_patch}"
    fi
    if [[ "${extra2_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra2_patch}"
    fi
    if [[ "${extra_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra_patch}"
    fi
    if [[ "${wp1256_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1256-ps3-nif-parse-phase-timing.patch"
    fi
    if [[ "${wp1255_timing_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1255-ps3-direct-prebuffer-hash-timing.patch"
    fi
    if [[ "${wp1250_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1250-ps3-vfs-open-breakdown-timing.patch"
    fi
    if [[ "${wp1228_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1228-ps3-image-load-phase-timing.patch"
    fi
    if [[ "${wp1255_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1255-ps3-direct-prebuffer-hash.patch"
    fi
    if [[ "${wp1254_timing_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1254-ps3-shared-constrained-bsa-nif-timing.patch"
    fi
    if [[ "${wp1254_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1254-ps3-shared-constrained-bsa-nif.patch"
    fi
    if [[ "${wp1253_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1253-ps3-shared-constrained-bsa-dds.patch"
    fi
    [[ -z "${marker_dump}" ]] || rm -f "${marker_dump}"
    cp -p "${backup_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
    cp -p "${backup_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
    cp -p "${backup_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
    rm -rf "${backup_root}"
}
trap restore_build_source EXIT

cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" "${backup_root}/inputmanagerimp.cpp"
cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" "${backup_root}/inputmanagerimp.hpp"
cp -p "${source_root}/apps/openmw/mwgui/savegamedialog.cpp" "${backup_root}/savegamedialog.cpp"
cp -p "${base_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
cp -p "${base_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
cp -p "${base_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"

grep -Fq prebufferSmallPs3Nif "${source_root}/components/nif/niffile.cpp"
grep -Fq OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE "${source_root}/components/nifosg/nifloader.cpp"
if grep -Fq 'class SharedFileReader final' "${source_root}/components/files/constrainedfilestreambuf.hpp"; then
    printf 'WP1256 cumulative candidate is already active in source\n' >&2
    exit 1
fi
bash "${repo_root}/scripts/apply-openmw-shared-constrained-bsa-dds-wp1253.sh" "${source_root}"
wp1253_applied=1
bash "${repo_root}/scripts/apply-openmw-shared-constrained-bsa-nif-wp1254.sh" "${source_root}"
wp1254_applied=1
bash "${repo_root}/scripts/apply-openmw-shared-constrained-bsa-nif-timing-wp1254.sh" "${source_root}"
wp1254_timing_applied=1
bash "${repo_root}/scripts/apply-openmw-direct-prebuffer-hash-wp1255.sh" "${source_root}"
wp1255_applied=1
if ! grep -Fq OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-image-load-phase-timing-wp1228.sh" "${source_root}"
    wp1228_applied=1
fi
if ! grep -Fq OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN "${source_root}/components/resource/imagemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-vfs-open-breakdown-timing-wp1250.sh" "${source_root}"
    wp1250_applied=1
fi
bash "${repo_root}/scripts/apply-openmw-direct-prebuffer-hash-timing-wp1255.sh" "${source_root}"
wp1255_timing_applied=1
bash "${repo_root}/scripts/apply-openmw-nif-parse-phase-timing-wp1256.sh" "${source_root}"
wp1256_applied=1
if [[ -n "${extra_apply_script}" ]]; then
    [[ -n "${extra_patch}" && -n "${extra_marker}" ]] || {
        printf 'WP1256 extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra_apply_script}" "${source_root}"
    extra_applied=1
fi
if [[ -n "${extra2_apply_script}" ]]; then
    [[ -n "${extra2_patch}" && -n "${extra2_marker}" ]] || {
        printf 'WP1256 second extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra2_apply_script}" "${source_root}"
    extra2_applied=1
fi
if [[ -n "${extra3_apply_script}" ]]; then
    [[ -n "${extra3_patch}" && -n "${extra3_marker}" ]] || {
        printf 'WP1256 third extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra3_apply_script}" "${source_root}"
    extra3_applied=1
fi
if [[ -n "${extra4_apply_script}" ]]; then
    [[ -n "${extra4_patch}" && -n "${extra4_marker}" ]] || {
        printf 'WP1256 fourth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra4_apply_script}" "${source_root}"
    extra4_applied=1
fi
if [[ -n "${extra5_apply_script}" ]]; then
    [[ -n "${extra5_patch}" && -n "${extra5_marker}" ]] || {
        printf 'WP1256 fifth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra5_apply_script}" "${source_root}"
    extra5_applied=1
fi
if [[ -n "${extra6_apply_script}" ]]; then
    [[ -n "${extra6_patch}" && -n "${extra6_marker}" ]] || {
        printf 'WP1256 sixth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra6_apply_script}" "${source_root}"
    extra6_applied=1
fi
if [[ -n "${extra7_apply_script}" ]]; then
    [[ -n "${extra7_patch}" && -n "${extra7_marker}" ]] || {
        printf 'WP1256 seventh extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra7_apply_script}" "${source_root}"
    extra7_applied=1
fi
if [[ -n "${extra8_apply_script}" ]]; then
    [[ -n "${extra8_patch}" && -n "${extra8_marker}" ]] || {
        printf 'WP1256 eighth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra8_apply_script}" "${source_root}"
    extra8_applied=1
fi
if [[ -n "${extra9_apply_script}" ]]; then
    [[ -n "${extra9_patch}" && -n "${extra9_marker}" ]] || {
        printf 'WP1256 ninth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra9_apply_script}" "${source_root}"
    extra9_applied=1
fi
if [[ -n "${extra10_apply_script}" ]]; then
    [[ -n "${extra10_patch}" && -n "${extra10_marker}" ]] || {
        printf 'WP1256 tenth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra10_apply_script}" "${source_root}"
    extra10_applied=1
fi
if [[ -n "${extra11_apply_script}" ]]; then
    [[ -n "${extra11_patch}" && -n "${extra11_marker}" ]] || {
        printf 'WP1256 eleventh extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra11_apply_script}" "${source_root}"
    extra11_applied=1
fi
if [[ -n "${extra12_apply_script}" ]]; then
    [[ -n "${extra12_patch}" && -n "${extra12_marker}" ]] || {
        printf 'WP1256 twelfth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra12_apply_script}" "${source_root}"
    extra12_applied=1
fi
if [[ -n "${extra13_apply_script}" ]]; then
    [[ -n "${extra13_patch}" && -n "${extra13_marker}" ]] || {
        printf 'WP1256 thirteenth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra13_apply_script}" "${source_root}"
    extra13_applied=1
fi
if [[ -n "${extra14_apply_script}" ]]; then
    [[ -n "${extra14_patch}" && -n "${extra14_marker}" ]] || {
        printf 'WP1256 fourteenth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra14_apply_script}" "${source_root}"
    extra14_applied=1
fi
if [[ -n "${extra15_apply_script}" ]]; then
    [[ -n "${extra15_patch}" && -n "${extra15_marker}" ]] || {
        printf 'WP1256 fifteenth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra15_apply_script}" "${source_root}"
    extra15_applied=1
fi
if [[ -n "${extra16_apply_script}" ]]; then
    [[ -n "${extra16_patch}" && -n "${extra16_marker}" ]] || {
        printf 'WP1256 sixteenth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra16_apply_script}" "${source_root}"
    extra16_applied=1
fi
if [[ -n "${extra17_apply_script}" ]]; then
    [[ -n "${extra17_patch}" && -n "${extra17_marker}" ]] || {
        printf 'WP1256 seventeenth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra17_apply_script}" "${source_root}"
    extra17_applied=1
fi
if [[ -n "${extra18_apply_script}" ]]; then
    [[ -n "${extra18_patch}" && -n "${extra18_marker}" ]] || {
        printf 'WP1256 eighteenth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra18_apply_script}" "${source_root}"
    extra18_applied=1
fi
if [[ -n "${extra19_apply_script}" ]]; then
    [[ -n "${extra19_patch}" && -n "${extra19_marker}" ]] || {
        printf 'WP1256 nineteenth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra19_apply_script}" "${source_root}"
    extra19_applied=1
fi
if [[ -n "${extra20_apply_script}" ]]; then
    [[ -n "${extra20_patch}" && -n "${extra20_marker}" ]] || {
        printf 'WP1256 twentieth extra diagnostic requires patch and marker\n' >&2
        exit 1
    }
    bash "${extra20_apply_script}" "${source_root}"
    extra20_applied=1
fi
[[ ! -e "${output_root}" ]] || {
    printf 'WP1256 output already exists: %s\n' "${output_root}" >&2
    exit 1
}

cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/${raw_name}"

marker_dump="$(mktemp /tmp/openmw-wp1256-strings.XXXXXX)"
strings "${output_root}/${raw_name}" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1256_NIF_PARSE_PHASE schema=1' \
    'direct_prebuffer_hash=%u' \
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
        printf 'WP1256 extra marker missing: %s\n' "${extra_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra2_marker}" ]]; then
    grep -Fq "${extra2_marker}" "${marker_dump}" || {
        printf 'WP1256 second extra marker missing: %s\n' "${extra2_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra3_marker}" ]]; then
    grep -Fq "${extra3_marker}" "${marker_dump}" || {
        printf 'WP1256 third extra marker missing: %s\n' "${extra3_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra4_marker}" ]]; then
    grep -Fq "${extra4_marker}" "${marker_dump}" || {
        printf 'WP1256 fourth extra marker missing: %s\n' "${extra4_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra5_marker}" ]]; then
    grep -Fq "${extra5_marker}" "${marker_dump}" || {
        printf 'WP1256 fifth extra marker missing: %s\n' "${extra5_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra6_marker}" ]]; then
    grep -Fq "${extra6_marker}" "${marker_dump}" || {
        printf 'WP1256 sixth extra marker missing: %s\n' "${extra6_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra7_marker}" ]]; then
    grep -Fq "${extra7_marker}" "${marker_dump}" || {
        printf 'WP1256 seventh extra marker missing: %s\n' "${extra7_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra8_marker}" ]]; then
    grep -Fq "${extra8_marker}" "${marker_dump}" || {
        printf 'WP1256 eighth extra marker missing: %s\n' "${extra8_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra9_marker}" ]]; then
    grep -Fq "${extra9_marker}" "${marker_dump}" || {
        printf 'WP1256 ninth extra marker missing: %s\n' "${extra9_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra10_marker}" ]]; then
    grep -Fq "${extra10_marker}" "${marker_dump}" || {
        printf 'WP1256 tenth extra marker missing: %s\n' "${extra10_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra11_marker}" ]]; then
    grep -Fq "${extra11_marker}" "${marker_dump}" || {
        printf 'WP1256 eleventh extra marker missing: %s\n' "${extra11_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra12_marker}" ]]; then
    grep -Fq "${extra12_marker}" "${marker_dump}" || {
        printf 'WP1256 twelfth extra marker missing: %s\n' "${extra12_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra13_marker}" ]]; then
    grep -Fq "${extra13_marker}" "${marker_dump}" || {
        printf 'WP1256 thirteenth extra marker missing: %s\n' "${extra13_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra14_marker}" ]]; then
    grep -Fq "${extra14_marker}" "${marker_dump}" || {
        printf 'WP1256 fourteenth extra marker missing: %s\n' "${extra14_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra15_marker}" ]]; then
    grep -Fq "${extra15_marker}" "${marker_dump}" || {
        printf 'WP1256 fifteenth extra marker missing: %s\n' "${extra15_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra16_marker}" ]]; then
    grep -Fq "${extra16_marker}" "${marker_dump}" || {
        printf 'WP1256 sixteenth extra marker missing: %s\n' "${extra16_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra17_marker}" ]]; then
    grep -Fq "${extra17_marker}" "${marker_dump}" || {
        printf 'WP1256 seventeenth extra marker missing: %s\n' "${extra17_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra18_marker}" ]]; then
    grep -Fq "${extra18_marker}" "${marker_dump}" || {
        printf 'WP1256 eighteenth extra marker missing: %s\n' "${extra18_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra19_marker}" ]]; then
    grep -Fq "${extra19_marker}" "${marker_dump}" || {
        printf 'WP1256 nineteenth extra marker missing: %s\n' "${extra19_marker}" >&2
        exit 1
    }
fi
if [[ -n "${extra20_marker}" ]]; then
    grep -Fq "${extra20_marker}" "${marker_dump}" || {
        printf 'WP1256 twentieth extra marker missing: %s\n' "${extra20_marker}" >&2
        exit 1
    }
fi
for retired in OPENMW_PS3_WP1227_NIF_FACTORY_LOOKUP OPENMW_PS3_WP1249_TEXTURE_PIPELINE \
    property_kind_us= node_setup_us= node_metadata_us= record_index_route= \
    bound_texture_profile= lazy_composite= composite_updaters= OPENMW_PS3_WP1183; do
    if grep -Fq "${retired}" "${marker_dump}"; then
        printf 'WP1256 contains retired probe: %s\n' "${retired}" >&2
        exit 1
    fi
done
sha256sum "${output_root}/${raw_name}"
