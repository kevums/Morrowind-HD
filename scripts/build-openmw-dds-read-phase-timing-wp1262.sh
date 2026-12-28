#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
osg_source_root="$(realpath "${OPENMW_PS3_WP1262_OSG_SOURCE_ROOT:-/home/kevums/.cache/openmw-ps3/wp430-final/osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db}")"
osg_build_root="$(realpath "${OPENMW_PS3_WP1262_OSG_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-ppu}")"
osg_prefix_root="$(realpath "${OPENMW_PS3_WP1262_OSG_PREFIX_ROOT:-/home/kevums/.cache/openmw-ps3/wp430-final/prefix-ppu}")"
output_root="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1262-dds-read-phase-timing-nativepack-v1}"
raw_name="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1262-v1-raw.elf}"
osg_source_file="${osg_source_root}/src/osgPlugins/dds/ReaderWriterDDS.cpp"
osg_object_file="${osg_build_root}/src/osgPlugins/dds/CMakeFiles/osgdb_dds.dir/ReaderWriterDDS.cpp.obj"
osg_build_archive="${osg_build_root}/lib/libosgdb_dds.a"
osg_prefix_archive="${osg_prefix_root}/lib/libosgdb_dds.a"
osg_ninja_deps="${osg_build_root}/.ninja_deps"
osg_ninja_log="${osg_build_root}/.ninja_log"
openmw_executable="${build_root}/openmw"
osg_patch="${repo_root}/overlays/openscenegraph-3.6.5/wp1262-ps3-dds-read-phase-timing.patch"
osg_extra_patch="${OPENMW_PS3_WP1262_OSG_EXTRA_PATCH:-}"
osg_extra_marker="${OPENMW_PS3_WP1262_OSG_EXTRA_MARKER:-}"
osg_extra2_patch="${OPENMW_PS3_WP1262_OSG_EXTRA2_PATCH:-}"
osg_extra2_marker="${OPENMW_PS3_WP1262_OSG_EXTRA2_MARKER:-}"
osg_extra3_patch="${OPENMW_PS3_WP1262_OSG_EXTRA3_PATCH:-}"
osg_extra3_marker="${OPENMW_PS3_WP1262_OSG_EXTRA3_MARKER:-}"
osg_extra4_patch="${OPENMW_PS3_WP1262_OSG_EXTRA4_PATCH:-}"
osg_extra4_marker="${OPENMW_PS3_WP1262_OSG_EXTRA4_MARKER:-}"
backup_root=""

expected_osg_source_sha256="ed85fb7c5a2a6edb9d7a71fc592c116bf32c91f528c23bce3bbcb2a60437994f"
expected_osg_object_sha256="1ce517e77a6526719b6c629aae1e80d96e9b77f568ecdab4d4e7912df7b33264"
expected_osg_archive_sha256="813e80b879b00ef1068d5d71435a0d39932e8ea5dc7b8ffd689686e4e929f259"
expected_ninja_deps_sha256="6941f55f31baad0be6b05338b88fe4e696d94ccd60827f661cd1561663be65dc"
expected_ninja_log_sha256="ac92bd6634da56c6bfe6c526556ebb801f42fa87043102c5640886718c6e4d3e"
expected_openmw_sha256="576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099"

sha256_of() {
    sha256sum "$1" | cut -d' ' -f1
}

restore_authoritative_builds() {
    local restore_status=0
    set +e
    cp -p "${backup_root}/ReaderWriterDDS.cpp" "${osg_source_file}" || restore_status=1
    cp -p "${backup_root}/ReaderWriterDDS.cpp.obj" "${osg_object_file}" || restore_status=1
    cp -p "${backup_root}/libosgdb_dds-build.a" "${osg_build_archive}" || restore_status=1
    cp -p "${backup_root}/libosgdb_dds-prefix.a" "${osg_prefix_archive}" || restore_status=1
    cp -p "${backup_root}/ninja_deps" "${osg_ninja_deps}" || restore_status=1
    cp -p "${backup_root}/ninja_log" "${osg_ninja_log}" || restore_status=1
    cp -p "${backup_root}/openmw" "${openmw_executable}" || restore_status=1
    if [[ "$(sha256_of "${osg_source_file}")" != "${expected_osg_source_sha256}" \
            || "$(sha256_of "${osg_object_file}")" != "${expected_osg_object_sha256}" \
            || "$(sha256_of "${osg_build_archive}")" != "${expected_osg_archive_sha256}" \
            || "$(sha256_of "${osg_prefix_archive}")" != "${expected_osg_archive_sha256}" \
            || "$(sha256_of "${osg_ninja_deps}")" != "${expected_ninja_deps_sha256}" \
            || "$(sha256_of "${osg_ninja_log}")" != "${expected_ninja_log_sha256}" \
            || "$(sha256_of "${openmw_executable}")" != "${expected_openmw_sha256}" ]]; then
        printf 'WP1262 failed to restore authoritative OSG/OpenMW build state\n' >&2
        restore_status=1
    fi
    rm -rf "${backup_root}"
    return "${restore_status}"
}

for required in "${osg_source_file}" "${osg_object_file}" "${osg_build_archive}" \
    "${osg_prefix_archive}" "${osg_ninja_deps}" "${osg_ninja_log}" \
    "${openmw_executable}" "${osg_patch}"; do
    [[ -f "${required}" ]] || {
        printf 'WP1262 input missing: %s\n' "${required}" >&2
        exit 1
    }
done
if [[ -n "${osg_extra_patch}" ]]; then
    [[ -f "${osg_extra_patch}" && -n "${osg_extra_marker}" ]] || {
        printf 'WP1262 optional OSG diagnostic requires patch and marker\n' >&2
        exit 1
    }
fi
if [[ -n "${osg_extra2_patch}" ]]; then
    [[ -f "${osg_extra2_patch}" && -n "${osg_extra2_marker}" ]] || {
        printf 'WP1262 optional second OSG diagnostic requires patch and marker\n' >&2
        exit 1
    }
fi
if [[ -n "${osg_extra3_patch}" ]]; then
    [[ -f "${osg_extra3_patch}" && -n "${osg_extra3_marker}" ]] || {
        printf 'WP1262 optional third OSG diagnostic requires patch and marker\n' >&2
        exit 1
    }
fi
if [[ -n "${osg_extra4_patch}" ]]; then
    [[ -f "${osg_extra4_patch}" && -n "${osg_extra4_marker}" ]] || {
        printf 'WP1262 optional fourth OSG diagnostic requires patch and marker\n' >&2
        exit 1
    }
fi
[[ ! -e "${output_root}" ]] || {
    printf 'WP1262 output already exists: %s\n' "${output_root}" >&2
    exit 1
}
[[ "$(sha256_of "${osg_source_file}")" == "${expected_osg_source_sha256}" \
    && "$(sha256_of "${osg_object_file}")" == "${expected_osg_object_sha256}" \
    && "$(sha256_of "${osg_build_archive}")" == "${expected_osg_archive_sha256}" \
    && "$(sha256_of "${osg_prefix_archive}")" == "${expected_osg_archive_sha256}" \
    && "$(sha256_of "${osg_ninja_deps}")" == "${expected_ninja_deps_sha256}" \
    && "$(sha256_of "${osg_ninja_log}")" == "${expected_ninja_log_sha256}" \
    && "$(sha256_of "${openmw_executable}")" == "${expected_openmw_sha256}" ]] || {
    printf 'WP1262 authoritative OSG/OpenMW build identity drifted\n' >&2
    exit 1
}

backup_root="$(mktemp -d /tmp/openmw-wp1262-osg.XXXXXX)"
cp -p "${osg_source_file}" "${backup_root}/ReaderWriterDDS.cpp"
cp -p "${osg_object_file}" "${backup_root}/ReaderWriterDDS.cpp.obj"
cp -p "${osg_build_archive}" "${backup_root}/libosgdb_dds-build.a"
cp -p "${osg_prefix_archive}" "${backup_root}/libosgdb_dds-prefix.a"
cp -p "${osg_ninja_deps}" "${backup_root}/ninja_deps"
cp -p "${osg_ninja_log}" "${backup_root}/ninja_log"
cp -p "${openmw_executable}" "${backup_root}/openmw"
trap restore_authoritative_builds EXIT

git -C "${osg_source_root}" apply --recount "${osg_patch}"
if [[ -n "${osg_extra_patch}" ]]; then
    git -C "${osg_source_root}" apply --check --recount "${osg_extra_patch}"
    git -C "${osg_source_root}" apply --recount "${osg_extra_patch}"
fi
if [[ -n "${osg_extra2_patch}" ]]; then
    git -C "${osg_source_root}" apply --check --recount "${osg_extra2_patch}"
    git -C "${osg_source_root}" apply --recount "${osg_extra2_patch}"
fi
if [[ -n "${osg_extra3_patch}" ]]; then
    git -C "${osg_source_root}" apply --check --recount "${osg_extra3_patch}"
    git -C "${osg_source_root}" apply --recount "${osg_extra3_patch}"
fi
if [[ -n "${osg_extra4_patch}" ]]; then
    git -C "${osg_source_root}" apply --check --recount "${osg_extra4_patch}"
    git -C "${osg_source_root}" apply --recount "${osg_extra4_patch}"
fi
cmake --build "${osg_build_root}" --target osgdb_dds --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
grep -aFq 'OPENMW_PS3_WP1262_DDS_READ_PHASE schema=1' "${osg_build_archive}"
if [[ -n "${osg_extra_marker}" ]]; then
    grep -aFq "${osg_extra_marker}" "${osg_build_archive}"
fi
if [[ -n "${osg_extra2_marker}" ]]; then
    grep -aFq "${osg_extra2_marker}" "${osg_build_archive}"
fi
if [[ -n "${osg_extra3_marker}" ]]; then
    grep -aFq "${osg_extra3_marker}" "${osg_build_archive}"
fi
if [[ -n "${osg_extra4_marker}" ]]; then
    grep -aFq "${osg_extra4_marker}" "${osg_build_archive}"
fi
cp "${osg_build_archive}" "${osg_prefix_archive}"

export OPENMW_PS3_WP1256_EXTRA5_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-dds-read-phase-activation-wp1262.sh"
export OPENMW_PS3_WP1256_EXTRA5_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1262-ps3-dds-read-phase-activation.patch"
export OPENMW_PS3_WP1256_EXTRA5_MARKER="OPENMW_PS3_WP1262_DDS_READ_PHASE schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${output_root}"
export OPENMW_PS3_WP1256_RAW_NAME="${raw_name}"
bash "${repo_root}/scripts/build-openmw-fused-nif-little-endian-read-timing-wp1261.sh" \
    "${source_root}" "${build_root}"

cp "${osg_build_archive}" "${output_root}/libosgdb_dds-wp1262.a"
sha256sum "${output_root}/${raw_name}" "${output_root}/libosgdb_dds-wp1262.a"
