#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
output_root="${OPENMW_PS3_WP1266_PRODUCTION_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1266-small-dds-16k-stream-buffer-production-nativepack-v1}"
raw_name="${OPENMW_PS3_WP1266_PRODUCTION_RAW_NAME:-openmw-wp1266-production-v1-raw.elf}"
extra_patch="${OPENMW_PS3_WP1266_PRODUCTION_EXTRA_PATCH:-}"
extra_check="${OPENMW_PS3_WP1266_PRODUCTION_EXTRA_CHECK:-}"
extra2_patch="${OPENMW_PS3_WP1266_PRODUCTION_EXTRA2_PATCH:-}"
extra2_check="${OPENMW_PS3_WP1266_PRODUCTION_EXTRA2_CHECK:-}"
extra3_patch="${OPENMW_PS3_WP1266_PRODUCTION_EXTRA3_PATCH:-}"
# Keep recovery inputs across WSL restarts; /tmp is cleared at boot.
backup_parent="${OPENMW_PS3_BUILD_BACKUP_ROOT:-${HOME}/.cache/openmw-ps3/build-backups}"
mkdir -p "${backup_parent}"
backup_root="$(mktemp -d "${backup_parent}/openmw-wp1266-production-parked.XXXXXX")"
wp1253_applied=0
wp1254_applied=0
wp1255_applied=0
wp1261_applied=0
wp1266_applied=0
extra_applied=0
extra2_applied=0
extra3_applied=0
marker_dump=""
expected_openmw_sha256="576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099"
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"

restore_build_source() {
    local restore_status=0
    set +e
    if [[ "${extra3_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra3_patch}" || restore_status=1
    fi
    if [[ "${extra2_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra2_patch}" || restore_status=1
    fi
    if [[ "${extra_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R "${extra_patch}" || restore_status=1
    fi
    if [[ "${wp1266_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1266-ps3-small-dds-16k-stream-buffer-production.patch" || restore_status=1
    fi
    if [[ "${wp1261_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1261-ps3-fused-nif-little-endian-read.patch" || restore_status=1
    fi
    if [[ "${wp1255_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1255-ps3-direct-prebuffer-hash.patch" || restore_status=1
    fi
    if [[ "${wp1254_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1254-ps3-shared-constrained-bsa-nif.patch" || restore_status=1
    fi
    if [[ "${wp1253_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount -R \
            "${repo_root}/overlays/openmw-0.51.0/wp1253-ps3-shared-constrained-bsa-dds.patch" || restore_status=1
    fi
    [[ -z "${marker_dump}" ]] || rm -f "${marker_dump}"
    cp -p "${backup_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" || restore_status=1
    cp -p "${backup_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" || restore_status=1
    cp -p "${backup_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp" || restore_status=1
    cp -p "${backup_root}/openmw" "${build_root}/openmw" || restore_status=1
    local source_file parked_file
    for source_file in "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" \
            "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" \
            "${source_root}/apps/openmw/mwgui/savegamedialog.cpp" "${build_root}/openmw"; do
        parked_file="${backup_root}/$(basename "${source_file}")"
        cmp -s "${parked_file}" "${source_file}" || restore_status=1
    done
    if [[ "${restore_status}" == 0 ]]; then
        rm -rf "${backup_root}"
    else
        printf 'WP1266 recovery backup retained: %s\n' "${backup_root}" >&2
    fi
    return "${restore_status}"
}

trap 'build_status=$?; restore_build_source || build_status=1; exit "${build_status}"' EXIT

cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" "${backup_root}/inputmanagerimp.cpp"
cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" "${backup_root}/inputmanagerimp.hpp"
cp -p "${source_root}/apps/openmw/mwgui/savegamedialog.cpp" "${backup_root}/savegamedialog.cpp"
cp -p "${build_root}/openmw" "${backup_root}/openmw"
[[ "$(sha256sum "${backup_root}/openmw" | cut -d' ' -f1)" == "${expected_openmw_sha256}" ]] || {
    printf 'WP1266 production input executable drifted\n' >&2
    exit 1
}
cp -p "${base_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
cp -p "${base_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
cp -p "${base_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"

grep -Fq prebufferSmallPs3Nif "${source_root}/components/nif/niffile.cpp"
grep -Fq OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE "${source_root}/components/nifosg/nifloader.cpp"
if grep -Fq 'class SharedFileReader final' "${source_root}/components/files/constrainedfilestreambuf.hpp"; then
    printf 'WP1266 cumulative production candidate is already active in source\n' >&2
    exit 1
fi

bash "${repo_root}/scripts/apply-openmw-shared-constrained-bsa-dds-wp1253.sh" "${source_root}"
wp1253_applied=1
bash "${repo_root}/scripts/apply-openmw-shared-constrained-bsa-nif-wp1254.sh" "${source_root}"
wp1254_applied=1
bash "${repo_root}/scripts/apply-openmw-direct-prebuffer-hash-wp1255.sh" "${source_root}"
wp1255_applied=1
bash "${repo_root}/scripts/apply-openmw-fused-nif-little-endian-read-wp1261.sh" "${source_root}"
wp1261_applied=1
git -C "${source_root}" apply --check --recount --unidiff-zero \
    "${repo_root}/overlays/openmw-0.51.0/wp1266-ps3-small-dds-16k-stream-buffer-production.patch"
git -C "${source_root}" apply --recount --unidiff-zero \
    "${repo_root}/overlays/openmw-0.51.0/wp1266-ps3-small-dds-16k-stream-buffer-production.patch"
wp1266_applied=1
if [[ -n "${extra_patch}" ]]; then
    git -C "${source_root}" apply --check --recount "${extra_patch}"
    git -C "${source_root}" apply --recount "${extra_patch}"
    extra_applied=1
    if [[ -n "${extra_check}" ]]; then
        grep -Fq "${extra_check}" "${source_root}/components/files/constrainedfilestreambuf.cpp"
    fi
fi
if [[ -n "${extra2_patch}" ]]; then
    git -C "${source_root}" apply --check --recount "${extra2_patch}"
    git -C "${source_root}" apply --recount "${extra2_patch}"
    extra2_applied=1
    if [[ -n "${extra2_check}" ]]; then
        grep -Fq "${extra2_check}" "${source_root}/components/files/constrainedfilestreambuf.cpp"
    fi
fi

if [[ -n "${extra3_patch}" ]]; then
    git -C "${source_root}" apply --check --recount "${extra3_patch}"
    git -C "${source_root}" apply --recount "${extra3_patch}"
    extra3_applied=1
fi

grep -Fq 'readLittleEndian32' "${source_root}/components/files/memorystream.hpp"
grep -Fq 'sPs3SmallDdsStreamLimit = 16 * 1024' "${source_root}/components/bsa/bsafile.cpp"
grep -Fq 'bool mPs3SmallDds = false' "${source_root}/components/files/constrainedfilestreambuf.hpp"
grep -Fq 'mPs3SmallDds ? sizeof(mBuffer) : 8192' "${source_root}/components/files/constrainedfilestreambuf.cpp"
[[ ! -e "${output_root}" ]] || {
    printf 'WP1266 production output already exists: %s\n' "${output_root}" >&2
    exit 1
}

cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime \
    --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
if [[ -n "${OPENMW_PS3_WP1313_SCENE_HEAP_CENSUS:-}" ]]; then
    python3 "${repo_root}/tools/relink_scene_heap_census_wp1313.py" \
        --source-root "${source_root}" --build-root "${build_root}" \
        --sdl-archive "${repo_root}/artifacts/diagnostics/wp1312-connection-id-ppu-v1/libSDL2.a" \
        --output "${output_root}/${raw_name}"
elif [[ -n "${OPENMW_PS3_WP1312_RELINK_SDL_ARCHIVE:-}" ]]; then
    # The relinker first reproduces the tested executable byte-for-byte with
    # the original SDL archive. A mismatch fails before any candidate link.
    python3 "${repo_root}/tools/relink_controller_candidate_wp1312.py" \
        --build-root "${build_root}" \
        --sdl-archive "${OPENMW_PS3_WP1312_RELINK_SDL_ARCHIVE}" \
        --output "${output_root}/${raw_name}"
else
    cmake --build "${build_root}" --target openmw \
        --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
    mkdir -p "${output_root}"
    cp "${build_root}/openmw" "${output_root}/${raw_name}"
fi

marker_dump="$(mktemp /tmp/openmw-wp1266-production-strings.XXXXXX)"
strings "${output_root}/${raw_name}" > "${marker_dump}"
for marker in \
    'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9' \
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    OPENMW_PS3_SOFTWARE_CURSOR_DRAW \
    OPENMW_PS3_NATIVE_DISPLAY_SETTINGS_SAVE \
    OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK; do
    grep -Fq "${marker}" "${marker_dump}" || {
        printf 'WP1266 production marker missing: %s\n' "${marker}" >&2
        exit 1
    }
done
for forbidden in OPENMW_PS3_WP1183 OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE \
    OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN OPENMW_PS3_WP1254_SHARED_BSA_NIF_ROUTE \
    OPENMW_PS3_WP1256_NIF_PARSE_PHASE OPENMW_PS3_WP1257_NIF_RECORD_CLASS \
    OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE OPENMW_PS3_WP1259_NIF_BUFFER_PHASE \
    OPENMW_PS3_WP1261_NIF_FUSED_LE_READ OPENMW_PS3_WP1262_DDS_READ_PHASE \
    OPENMW_PS3_WP1263_SHARED_BSA_READ_PHASE OPENMW_PS3_WP1265_DDS_LOGICAL \
    OPENMW_PS3_WP1266_SMALL_DDS_STREAM_BUFFER OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED \
    OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ \
    OPENMW_PS3_WP1278_CURRENT_OSG_GRAPH_PHASE OPENMW_PS3_WP1281_OSG_ARRAY_PROFILE \
    OPENMW_PS3_WP1282_NIGEOMETRY_RESIDUAL_PROFILE OPENMW_PS3_WP1283_OSG_ARRAY_SETTER_PROFILE \
    OPENMW_PS3_WP1288_OSG_SETTER_CLOCK_CONTROL OPENMW_PS3_WP1289_OSG_SETTER_SUBPHASE_PROFILE \
    OPENMW_PS3_WP1290_VBO_INTERNAL_PROFILE openmw_ps3_wp1289_osg_setter_profile_begin \
    openmw_ps3_wp1290_vbo_profile_begin \
    direct_prebuffer_hash= prebuffer_bytes= \
    record_index_route= bound_texture_profile= lazy_composite= composite_updaters=; do
    if grep -Fq "${forbidden}" "${marker_dump}"; then
        printf 'WP1266 production image contains diagnostic marker: %s\n' "${forbidden}" >&2
        exit 1
    fi
done

opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW \
    "${output_root}/${raw_name}" | awk '$2 == ".opd" { print $6 }')"
raw_sha256="$(sha256sum "${output_root}/${raw_name}" | cut -d' ' -f1)"
printf 'WP1266_PRODUCTION_BUILD_COMPLETE output=%s opd_size=%s raw_sha256=%s\n' \
    "${output_root}" "${opd_size}" "${raw_sha256}"
