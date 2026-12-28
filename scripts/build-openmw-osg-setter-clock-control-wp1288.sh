#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA17_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-osg-array-setter-profile-wp1283.sh"
export OPENMW_PS3_WP1256_EXTRA17_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1283-ps3-osg-array-setter-profile.patch"
export OPENMW_PS3_WP1256_EXTRA17_MARKER="OPENMW_PS3_WP1283_OSG_ARRAY_SETTER_PROFILE schema=1"
export OPENMW_PS3_WP1256_EXTRA18_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-osg-setter-clock-control-wp1288.sh"
export OPENMW_PS3_WP1256_EXTRA18_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1288-ps3-osg-setter-clock-control.patch"
export OPENMW_PS3_WP1256_EXTRA18_MARKER="OPENMW_PS3_WP1288_OSG_SETTER_CLOCK_CONTROL schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1288-osg-setter-clock-control-nativepack-v1"
export OPENMW_PS3_WP1256_RAW_NAME="openmw-wp1288-v1-raw.elf"
exec bash "${repo_root}/scripts/build-openmw-current-nigeometry-residual-profile-wp1282.sh" "$@"
