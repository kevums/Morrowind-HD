#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
osg_root="/home/kevums/.cache/openmw-ps3/wp430-final/osg"
osg_source="${osg_root}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db"
osg_build="${osg_root}/build-ppu"
osg_prefix="/home/kevums/.cache/openmw-ps3/wp430-final/prefix-ppu"
output="${OPENMW_PS3_WP1294_OUTPUT_ROOT:-${root}/artifacts/diagnostics/wp1294-direct-vbo-scan-production-nativepack-v1}"
raw_name="${OPENMW_PS3_WP1294_RAW_NAME:-openmw-wp1294-production-v1-raw.elf}"
patch="${root}/overlays/openscenegraph-3.6.5/wp1293-ps3-direct-vbo-array-scan.patch"

# The inner cumulative producer owns the DDS files and OpenMW source overlays.
# This outer transaction owns Geometry and restores shared Ninja metadata before
# invoking that producer, then verifies all seven original outputs on return.
files=(
    "${osg_source}/src/osg/Geometry.cpp"
    "${osg_build}/src/osg/CMakeFiles/osg.dir/Geometry.cpp.obj"
    "${osg_build}/lib/libosg.a"
    "${osg_prefix}/lib/libosg.a"
    "${osg_build}/.ninja_deps"
    "${osg_build}/.ninja_log"
    "${build_root}/openmw"
)
hashes=(
    367261ace0f3ebf633a80e4a5c688c052dd9b18af31bb292427702db0888626a
    b55237409e84f860a94194716d2f7f2fc310406253fc6261010d2e7e81c55e37
    b04ebee5e6e3e9ed426ffbd770b9ac51777a15ccd2befd280f047fa8f3b2b8ef
    b04ebee5e6e3e9ed426ffbd770b9ac51777a15ccd2befd280f047fa8f3b2b8ef
    6941f55f31baad0be6b05338b88fe4e696d94ccd60827f661cd1561663be65dc
    ac92bd6634da56c6bfe6c526556ebb801f42fa87043102c5640886718c6e4d3e
    576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099
)
verify_originals() {
    local i
    for i in "${!files[@]}"; do
        [[ "$(sha256sum "${files[i]}" | cut -d' ' -f1)" == "${hashes[i]}" ]] || {
            printf 'WP1294 authoritative file identity mismatch: %s\n' "${files[i]}" >&2
            return 1
        }
    done
}
verify_originals
[[ ! -e "${output}" && -f "${patch}" ]] || { printf 'WP1294 output exists or patch missing\n' >&2; exit 1; }
# Keep recovery inputs across WSL restarts; /tmp is cleared at boot.
backup_parent="${OPENMW_PS3_BUILD_BACKUP_ROOT:-${HOME}/.cache/openmw-ps3/build-backups}"
mkdir -p "${backup_parent}"
backup="$(mktemp -d "${backup_parent}/openmw-wp1294-production.XXXXXX")"
for i in "${!files[@]}"; do cp -p "${files[i]}" "${backup}/${i}"; done
restore() {
    local status=0 i
    set +e
    for i in "${!files[@]}"; do cp -p "${backup}/${i}" "${files[i]}" || status=1; done
    verify_originals || status=1
    if [[ "${status}" == 0 ]]; then rm -rf "${backup}"; fi
    return "${status}"
}
trap 'build_status=$?; restore || build_status=1; exit "${build_status}"' EXIT

git -C "${osg_source}" apply --check --recount "${patch}"
git -C "${osg_source}" apply --recount "${patch}"
grep -Fq 'WP1293: preserve getArrayList' "${files[0]}"
cmake --build "${osg_build}" --target osg --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cp "${files[2]}" "${files[3]}"
cp -p "${backup}/4" "${files[4]}"
cp -p "${backup}/5" "${files[5]}"

export OPENMW_PS3_WP1269_OSG_EXTRA_PATCH="${root}/overlays/openscenegraph-3.6.5/wp1271-ps3-fused-dds-header-read-production.patch"
export OPENMW_PS3_WP1269_OSG_EXTRA_CHECK='unsigned char ps3HeaderBytes[4 + sizeof(ddsd)];'
export OPENMW_PS3_WP1266_PRODUCTION_EXTRA2_PATCH="${root}/overlays/openmw-0.51.0/wp1277-ps3-direct-sysfs-shared-read-production.patch"
export OPENMW_PS3_WP1266_PRODUCTION_EXTRA2_CHECK='File::readUnbufferedNative(mFile, destination, count);'
export OPENMW_PS3_WP1269_PRODUCTION_OUTPUT_ROOT="${output}"
export OPENMW_PS3_WP1269_PRODUCTION_RAW_NAME="${raw_name}"
bash "${root}/scripts/build-openmw-fused-dds-unbuffered-interaction-production-wp1269.sh" "${source_root}" "${build_root}"

# Retain the small candidate object for inspecting the actual PPU lookup code.
cp "${files[1]}" "${output}/Geometry-wp1294.cpp.obj"
sha256sum "${files[0]}" "${files[1]}" "${files[2]}" "${output}/${raw_name}" > "${output}/BUILD-SHA256SUMS"
printf 'WP1294_PRODUCTION_BUILD_COMPLETE output=%s\n' "${output}"
