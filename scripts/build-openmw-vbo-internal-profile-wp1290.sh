#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
osg_source_root="$(realpath "${OPENMW_PS3_WP1290_OSG_SOURCE_ROOT:-/home/kevums/.cache/openmw-ps3/wp430-final/osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db}")"
osg_build_root="$(realpath "${OPENMW_PS3_WP1290_OSG_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-ppu}")"
osg_prefix_root="$(realpath "${OPENMW_PS3_WP1290_OSG_PREFIX_ROOT:-/home/kevums/.cache/openmw-ps3/wp430-final/prefix-ppu}")"
osg_source_file="${osg_source_root}/src/osg/Geometry.cpp"
osg_object_file="${osg_build_root}/src/osg/CMakeFiles/osg.dir/Geometry.cpp.obj"
osg_build_archive="${osg_build_root}/lib/libosg.a"
osg_prefix_archive="${osg_prefix_root}/lib/libosg.a"
osg_ninja_deps="${osg_build_root}/.ninja_deps"
osg_ninja_log="${osg_build_root}/.ninja_log"
openmw_executable="${build_root}/openmw"
osg_parent_patch="${repo_root}/overlays/openscenegraph-3.6.5/wp1289-ps3-geometry-setter-subphase-profile.patch"
osg_patch="${repo_root}/overlays/openscenegraph-3.6.5/wp1290-ps3-vbo-internal-profile.patch"
output_root="${repo_root}/artifacts/diagnostics/wp1290-vbo-internal-profile-nativepack-v1"
raw_name="openmw-wp1290-v1-raw.elf"
backup_root=""

expected_osg_source_sha256="367261ace0f3ebf633a80e4a5c688c052dd9b18af31bb292427702db0888626a"
expected_osg_object_sha256="b55237409e84f860a94194716d2f7f2fc310406253fc6261010d2e7e81c55e37"
expected_osg_archive_sha256="b04ebee5e6e3e9ed426ffbd770b9ac51777a15ccd2befd280f047fa8f3b2b8ef"
expected_ninja_deps_sha256="6941f55f31baad0be6b05338b88fe4e696d94ccd60827f661cd1561663be65dc"
expected_ninja_log_sha256="ac92bd6634da56c6bfe6c526556ebb801f42fa87043102c5640886718c6e4d3e"
expected_openmw_sha256="576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099"

sha256_of() {
    sha256sum "$1" | cut -d' ' -f1
}

restore_authoritative_builds() {
    local restore_status=0
    [[ -n "${backup_root}" ]] || return 0
    set +e
    cp -p "${backup_root}/Geometry.cpp" "${osg_source_file}" || restore_status=1
    cp -p "${backup_root}/Geometry.cpp.obj" "${osg_object_file}" || restore_status=1
    cp -p "${backup_root}/libosg-build.a" "${osg_build_archive}" || restore_status=1
    cp -p "${backup_root}/libosg-prefix.a" "${osg_prefix_archive}" || restore_status=1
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
        printf 'WP1290 failed to restore authoritative OSG/OpenMW build state\n' >&2
        restore_status=1
    fi
    rm -rf "${backup_root}"
    backup_root=""
    return "${restore_status}"
}

for required in "${osg_source_file}" "${osg_object_file}" "${osg_build_archive}" \
        "${osg_prefix_archive}" "${osg_ninja_deps}" "${osg_ninja_log}" \
        "${openmw_executable}" "${osg_parent_patch}" "${osg_patch}"; do
    [[ -f "${required}" ]] || {
        printf 'WP1290 build input missing: %s\n' "${required}" >&2
        exit 1
    }
done
[[ ! -e "${output_root}" ]] || {
    printf 'WP1290 output already exists: %s\n' "${output_root}" >&2
    exit 1
}
[[ "$(sha256_of "${osg_source_file}")" == "${expected_osg_source_sha256}" \
    && "$(sha256_of "${osg_object_file}")" == "${expected_osg_object_sha256}" \
    && "$(sha256_of "${osg_build_archive}")" == "${expected_osg_archive_sha256}" \
    && "$(sha256_of "${osg_prefix_archive}")" == "${expected_osg_archive_sha256}" \
    && "$(sha256_of "${osg_ninja_deps}")" == "${expected_ninja_deps_sha256}" \
    && "$(sha256_of "${osg_ninja_log}")" == "${expected_ninja_log_sha256}" \
    && "$(sha256_of "${openmw_executable}")" == "${expected_openmw_sha256}" ]] || {
    printf 'WP1290 authoritative OSG/OpenMW build identity drifted\n' >&2
    exit 1
}

backup_root="$(mktemp -d /tmp/openmw-wp1290-vbo.XXXXXX)"
cp -p "${osg_source_file}" "${backup_root}/Geometry.cpp"
cp -p "${osg_object_file}" "${backup_root}/Geometry.cpp.obj"
cp -p "${osg_build_archive}" "${backup_root}/libosg-build.a"
cp -p "${osg_prefix_archive}" "${backup_root}/libosg-prefix.a"
cp -p "${osg_ninja_deps}" "${backup_root}/ninja_deps"
cp -p "${osg_ninja_log}" "${backup_root}/ninja_log"
cp -p "${openmw_executable}" "${backup_root}/openmw"
trap restore_authoritative_builds EXIT

git -C "${osg_source_root}" apply --check --recount "${osg_parent_patch}"
git -C "${osg_source_root}" apply --recount "${osg_parent_patch}"
git -C "${osg_source_root}" apply --check --recount "${osg_patch}"
git -C "${osg_source_root}" apply --recount "${osg_patch}"
cmake --build "${osg_build_root}" --target osg --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
grep -Fq 'openmw_ps3_wp1290_vbo_profile_begin' "${osg_source_file}"
cp "${osg_build_archive}" "${osg_prefix_archive}"

patched_osg_object_sha256="$(sha256_of "${osg_object_file}")"
patched_osg_archive_sha256="$(sha256_of "${osg_build_archive}")"
cp -p "${backup_root}/ninja_deps" "${osg_ninja_deps}"
cp -p "${backup_root}/ninja_log" "${osg_ninja_log}"
export OPENMW_PS3_WP1256_EXTRA17_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-osg-array-setter-profile-wp1283.sh"
export OPENMW_PS3_WP1256_EXTRA17_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1283-ps3-osg-array-setter-profile.patch"
export OPENMW_PS3_WP1256_EXTRA17_MARKER="OPENMW_PS3_WP1283_OSG_ARRAY_SETTER_PROFILE schema=1"
export OPENMW_PS3_WP1256_EXTRA18_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-osg-setter-clock-control-wp1288.sh"
export OPENMW_PS3_WP1256_EXTRA18_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1288-ps3-osg-setter-clock-control.patch"
export OPENMW_PS3_WP1256_EXTRA18_MARKER="OPENMW_PS3_WP1288_OSG_SETTER_CLOCK_CONTROL schema=1"
export OPENMW_PS3_WP1256_EXTRA19_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-osg-setter-subphase-profile-wp1289.sh"
export OPENMW_PS3_WP1256_EXTRA19_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1289-ps3-osg-setter-subphase-profile.patch"
export OPENMW_PS3_WP1256_EXTRA19_MARKER="OPENMW_PS3_WP1289_OSG_SETTER_SUBPHASE_PROFILE schema=1"
export OPENMW_PS3_WP1256_EXTRA20_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-vbo-internal-profile-wp1290.sh"
export OPENMW_PS3_WP1256_EXTRA20_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1290-ps3-vbo-internal-profile.patch"
export OPENMW_PS3_WP1256_EXTRA20_MARKER="OPENMW_PS3_WP1290_VBO_INTERNAL_PROFILE schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${output_root}"
export OPENMW_PS3_WP1256_RAW_NAME="${raw_name}"
bash "${repo_root}/scripts/build-openmw-current-nigeometry-residual-profile-wp1282.sh" \
    "${source_root}" "${build_root}"

printf 'WP1290_VBO_INTERNAL_BUILD_COMPLETE output=%s raw_sha256=%s osg_object_sha256=%s osg_archive_sha256=%s\n' \
    "${output_root}" "$(sha256_of "${output_root}/${raw_name}")" \
    "${patched_osg_object_sha256}" "${patched_osg_archive_sha256}"
