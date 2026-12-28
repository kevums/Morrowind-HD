#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
osg_source_root="$(realpath "${OPENMW_PS3_WP1269_OSG_SOURCE_ROOT:-/home/kevums/.cache/openmw-ps3/wp430-final/osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db}")"
osg_build_root="$(realpath "${OPENMW_PS3_WP1269_OSG_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-ppu}")"
osg_prefix_root="$(realpath "${OPENMW_PS3_WP1269_OSG_PREFIX_ROOT:-/home/kevums/.cache/openmw-ps3/wp430-final/prefix-ppu}")"
osg_source_file="${osg_source_root}/src/osgPlugins/dds/ReaderWriterDDS.cpp"
osg_object_file="${osg_build_root}/src/osgPlugins/dds/CMakeFiles/osgdb_dds.dir/ReaderWriterDDS.cpp.obj"
osg_build_archive="${osg_build_root}/lib/libosgdb_dds.a"
osg_prefix_archive="${osg_prefix_root}/lib/libosgdb_dds.a"
osg_ninja_deps="${osg_build_root}/.ninja_deps"
osg_ninja_log="${osg_build_root}/.ninja_log"
openmw_executable="${build_root}/openmw"
osg_patch="${repo_root}/overlays/openscenegraph-3.6.5/wp1267-ps3-fused-dds-payload-read-production.patch"
osg_extra_patch="${OPENMW_PS3_WP1269_OSG_EXTRA_PATCH:-}"
osg_extra_check="${OPENMW_PS3_WP1269_OSG_EXTRA_CHECK:-}"
output_root="${OPENMW_PS3_WP1269_PRODUCTION_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1269-fused-dds-unbuffered-interaction-production-nativepack-v1}"
raw_name="${OPENMW_PS3_WP1269_PRODUCTION_RAW_NAME:-openmw-wp1269-production-v1-raw.elf}"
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
        printf 'WP1269 failed to restore authoritative OSG/OpenMW build state\n' >&2
        restore_status=1
    fi
    if [[ "${restore_status}" == 0 ]]; then
        rm -rf "${backup_root}"
    else
        printf 'WP1269 recovery backup retained: %s\n' "${backup_root}" >&2
    fi
    return "${restore_status}"
}

for required in "${osg_source_file}" "${osg_object_file}" "${osg_build_archive}" \
    "${osg_prefix_archive}" "${osg_ninja_deps}" "${osg_ninja_log}" \
    "${openmw_executable}" "${osg_patch}"; do
    [[ -f "${required}" ]] || {
        printf 'WP1269 production input missing: %s\n' "${required}" >&2
        exit 1
    }
done
if [[ -n "${osg_extra_patch}" && ! -f "${osg_extra_patch}" ]]; then
    printf 'WP1269 production extra OSG patch missing: %s\n' "${osg_extra_patch}" >&2
    exit 1
fi
[[ ! -e "${output_root}" ]] || {
    printf 'WP1269 production output already exists: %s\n' "${output_root}" >&2
    exit 1
}
[[ "$(sha256_of "${osg_source_file}")" == "${expected_osg_source_sha256}" \
    && "$(sha256_of "${osg_object_file}")" == "${expected_osg_object_sha256}" \
    && "$(sha256_of "${osg_build_archive}")" == "${expected_osg_archive_sha256}" \
    && "$(sha256_of "${osg_prefix_archive}")" == "${expected_osg_archive_sha256}" \
    && "$(sha256_of "${osg_ninja_deps}")" == "${expected_ninja_deps_sha256}" \
    && "$(sha256_of "${osg_ninja_log}")" == "${expected_ninja_log_sha256}" \
    && "$(sha256_of "${openmw_executable}")" == "${expected_openmw_sha256}" ]] || {
    printf 'WP1269 authoritative OSG/OpenMW build identity drifted\n' >&2
    exit 1
}

# Keep recovery inputs across WSL restarts; /tmp is cleared at boot.
backup_parent="${OPENMW_PS3_BUILD_BACKUP_ROOT:-${HOME}/.cache/openmw-ps3/build-backups}"
mkdir -p "${backup_parent}"
backup_root="$(mktemp -d "${backup_parent}/openmw-wp1269-production-osg.XXXXXX")"
cp -p "${osg_source_file}" "${backup_root}/ReaderWriterDDS.cpp"
cp -p "${osg_object_file}" "${backup_root}/ReaderWriterDDS.cpp.obj"
cp -p "${osg_build_archive}" "${backup_root}/libosgdb_dds-build.a"
cp -p "${osg_prefix_archive}" "${backup_root}/libosgdb_dds-prefix.a"
cp -p "${osg_ninja_deps}" "${backup_root}/ninja_deps"
cp -p "${osg_ninja_log}" "${backup_root}/ninja_log"
cp -p "${openmw_executable}" "${backup_root}/openmw"
trap 'build_status=$?; restore_authoritative_builds || build_status=1; exit "${build_status}"' EXIT

git -C "${osg_source_root}" apply --check --recount "${osg_patch}"
git -C "${osg_source_root}" apply --recount "${osg_patch}"
if [[ -n "${osg_extra_patch}" ]]; then
    git -C "${osg_source_root}" apply --check --recount "${osg_extra_patch}"
    git -C "${osg_source_root}" apply --recount "${osg_extra_patch}"
fi
cmake --build "${osg_build_root}" --target osgdb_dds --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
grep -Fq 'const unsigned int requestedPayloadBytes = sizeWithMipmaps;' "${osg_source_file}"
if [[ -n "${osg_extra_check}" ]]; then
    grep -Fq "${osg_extra_check}" "${osg_source_file}"
fi
cp "${osg_build_archive}" "${osg_prefix_archive}"

export OPENMW_PS3_WP1266_PRODUCTION_OUTPUT_ROOT="${output_root}"
export OPENMW_PS3_WP1266_PRODUCTION_RAW_NAME="${raw_name}"
export OPENMW_PS3_WP1266_PRODUCTION_EXTRA_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1268-ps3-unbuffered-shared-bsa-reader-production.patch"
export OPENMW_PS3_WP1266_PRODUCTION_EXTRA_CHECK="File::setUnbuffered(mFile);"
bash "${repo_root}/scripts/build-openmw-small-dds-16k-stream-buffer-production-wp1266.sh" \
    "${source_root}" "${build_root}"

printf 'WP1269_PRODUCTION_BUILD_COMPLETE output=%s raw_sha256=%s\n' \
    "${output_root}" "$(sha256_of "${output_root}/${raw_name}")"
