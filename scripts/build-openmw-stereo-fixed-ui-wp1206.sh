#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
output_root="${repo_root}/artifacts/diagnostics/wp1206-stereo-fixed-ui-nativepack-v4"
backup_root="$(mktemp -d /tmp/openmw-wp1206-parked.XXXXXX)"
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

for marker in OPENMW_PS3_WP1205_1080P_SBS_REQUEST \
  OPENMW_PS3_STEREO_TARGETS \
  fixed_ui_authoritative_duplications= \
  fixed_ui_redundant_suppressions= \
  stereo_ui_deferred= \
  stereo_ui_flushed= \
  OPENMW_PS3_WP1203_PROFILE_SCALED_WATER_DRIFT \
  OPENMW_PS3_WP1202_COARSE_CANDIDATE_REFILL \
  OPENMW_PS3_WP1193_CONTROLLER_UI; do
    grep -Fq "${marker}" \
      "${repo_root}/platform/ps3/frontend/Ps3PreGameRuntime.cpp" \
      "${repo_root}/platform/ps3/renderer/StereoDrawRoutingPolicy.hpp" \
      "${repo_root}/platform/ps3/rsx/RsxRenderDevice.cpp" \
      "${source_root}/apps/openmw/mwrender/water.cpp" \
      "${source_root}/apps/openmw/mwrender/objectpaging.cpp" \
      "${source_root}/apps/openmw/mwgui/controllerbuttonsoverlay.cpp"
done
[[ ! -e "${output_root}" ]] || {
    printf 'WP1206 output already exists: %s\n' "${output_root}" >&2
    exit 1
}
bash "${repo_root}/scripts/apply-openmw-ps3-stereo-eye-route-wp1205.sh" \
  "${source_root}"
cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime \
  --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1206-v4-raw.elf"
sha256sum "${output_root}/openmw-wp1206-v4-raw.elf"
