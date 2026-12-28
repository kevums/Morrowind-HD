#!/usr/bin/env bash
set -euo pipefail
repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
output_root="${repo_root}/artifacts/diagnostics/wp1230-constrained-stream-bulk-read-nativepack-v1"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
backup_root="$(mktemp -d /tmp/openmw-wp1230-parked.XXXXXX)"
export PS3DEV="${PS3DEV:-/home/kevums/.local/ps3dev-gcc13-wp1064-os}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/bin:${PS3DEV}/ppu/bin:${PATH}"
restore_parked() {
    cp -p "${backup_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
    cp -p "${backup_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
    cp -p "${backup_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
    rm -rf "${backup_root}"
}
trap restore_parked EXIT
cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp" "${backup_root}/inputmanagerimp.cpp"
cp -p "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp" "${backup_root}/inputmanagerimp.hpp"
cp -p "${source_root}/apps/openmw/mwgui/savegamedialog.cpp" "${backup_root}/savegamedialog.cpp"
cp -p "${base_root}/inputmanagerimp.cpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
cp -p "${base_root}/inputmanagerimp.hpp" "${source_root}/apps/openmw/mwinput/inputmanagerimp.hpp"
cp -p "${base_root}/savegamedialog.cpp" "${source_root}/apps/openmw/mwgui/savegamedialog.cpp"
if ! grep -Fq OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE "${source_root}/components/resource/scenemanager.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-image-load-phase-timing-wp1228.sh" "${source_root}"
fi
if ! grep -Fq 'ConstrainedFileStreamBuf::xsgetn' "${source_root}/components/files/constrainedfilestreambuf.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-constrained-stream-bulk-read-wp1230.sh" "${source_root}"
fi
[[ ! -e "${output_root}" ]] || { printf 'WP1230 output already exists: %s\n' "${output_root}" >&2; exit 1; }
cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1230-v1-raw.elf"
grep -Fq OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE < <(strings "${output_root}/openmw-wp1230-v1-raw.elf")
if grep -Fq OPENMW_PS3_WP1229_TEXTURE_MISS_PROFILE < <(strings "${output_root}/openmw-wp1230-v1-raw.elf"); then
    printf 'WP1230 image contains the retired WP1229 probe\n' >&2
    exit 1
fi
if grep -Fq OPENMW_PS3_WP1183 < <(strings "${output_root}/openmw-wp1230-v1-raw.elf"); then
    printf 'WP1230 image contains parked WP1183 diagnostics\n' >&2
    exit 1
fi
sha256sum "${output_root}/openmw-wp1230-v1-raw.elf"
