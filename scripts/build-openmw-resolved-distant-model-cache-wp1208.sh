#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
build_root="$(realpath "${2:-/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build}")"
rsx_build_root="$(realpath "${OPENMW_PS3_RSX_BUILD_ROOT:-/home/kevums/.cache/openmw-ps3/wp932-rsx}")"
base_root="$(realpath "${repo_root}/.cache/wp1183-source-base")"
output_root="${repo_root}/artifacts/diagnostics/wp1208-resolved-distant-model-cache-nativepack-v1"
backup_root="$(mktemp -d /tmp/openmw-wp1208-parked.XXXXXX)"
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

if ! grep -Fq OPENMW_PS3_WP1207_DISTANCE_CACHE_CHUNK \
    "${source_root}/apps/openmw/mwrender/objectpaging.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-cached-distant-reference-distance-wp1207.sh" \
      "${source_root}"
fi
if ! grep -Fq OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK \
    "${source_root}/apps/openmw/mwrender/objectpaging.cpp"; then
    bash "${repo_root}/scripts/apply-openmw-resolved-distant-model-cache-wp1208.sh" \
      "${source_root}"
fi
for marker in OPENMW_PS3_WP1208_RESOLVED_DISTANT_MODEL_CACHE \
  OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK \
  OPENMW_PS3_WP1207_DISTANCE_CACHE_CHUNK \
  OPENMW_PS3_WP1203_PROFILE_SCALED_WATER_DRIFT \
  OPENMW_PS3_WP1202_COARSE_CANDIDATE_REFILL \
  OPENMW_PS3_WP1193_CONTROLLER_UI \
  stereo_ui_deferred=; do
    grep -Fq "${marker}" \
      "${source_root}/apps/openmw/mwrender/objectpaging.cpp" \
      "${source_root}/apps/openmw/mwrender/water.cpp" \
      "${source_root}/apps/openmw/mwgui/controllerbuttonsoverlay.cpp" \
      "${repo_root}/platform/ps3/rsx/RsxRenderDevice.cpp"
done
[[ ! -e "${output_root}" ]] || {
    printf 'WP1208 output already exists: %s\n' "${output_root}" >&2
    exit 1
}
cmake --build "${rsx_build_root}" --target openmw_ps3_rsx_runtime \
  --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
cmake --build "${build_root}" --target openmw --parallel "${OPENMW_PS3_BUILD_JOBS:-2}"
mkdir -p "${output_root}"
cp "${build_root}/openmw" "${output_root}/openmw-wp1208-v1-raw.elf"
sha256sum "${output_root}/openmw-wp1208-v1-raw.elf"
