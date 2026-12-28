#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
output_root="${repo_root}/artifacts/diagnostics/wp1216-rsx-software-cursor-nativepack-v2"
backup_root="$(mktemp -d /tmp/openmw-wp1216-parked.XXXXXX)"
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

if ! grep -Fq OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK \
    "${source_root}/apps/openmw/mwrender/objectpaging.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-resolved-distant-model-cache-wp1208.sh" \
        "${source_root}"
fi
if ! grep -Fq 'name="Ps3DisplayTab"' \
    "${source_root}/files/data/mygui/openmw_settings_window.layout"; then
    bash "${repo_root}/scripts/apply-openmw-ps3-display-settings-ui-wp1209.sh" \
        "${source_root}"
fi
if ! grep -Fq 'OPENMW_PS3_SOFTWARE_CURSOR schema=2' \
    "${source_root}/apps/openmw/mwgui/windowmanagerimp.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-ps3-rsx-software-cursor-wp1216.sh" \
        "${source_root}"
fi
for marker in \
    'submitSoftwareCursor(viewport)' \
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2'; do
    grep -Fq "${marker}" \
        "${source_root}/components/myguiplatform/myguirendermanager.cpp" \
        "${source_root}/apps/openmw/mwgui/windowmanagerimp.cpp"
done
for marker in \
    'OPENMW_PS3_SOFTWARE_CURSOR_SUBMIT' \
    'packet.softwareCursor = true' \
    'FrontSlots = 512' \
    'program_front_hits='; do
    grep -Fq "${marker}" \
        "${repo_root}/platform/ps3/osg/OsgMyGuiBridge.cpp" \
        "${repo_root}/platform/ps3/osg/OsgProgramPermutation.hpp" \
        "${repo_root}/platform/ps3/osg/OsgNativeWorldBridge.cpp"
done
grep -Fq 'OPENMW_PS3_SOFTWARE_CURSOR_DRAW' \
    "${repo_root}/platform/ps3/rsx/RsxNativeWorldBackend.cpp"
[[ ! -e "${output_root}" ]] || {
    printf 'WP1216 output already exists: %s\n' "${output_root}" >&2
    exit 1
}
cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime \
    --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw \
    --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1216-v2-raw.elf"
sha256sum "${output_root}/openmw-wp1216-v2-raw.elf"
