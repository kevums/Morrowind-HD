#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA16_APPLY_SCRIPT="${OPENMW_PS3_WP1256_EXTRA16_APPLY_SCRIPT:-${repo_root}/scripts/apply-openmw-current-nigeometry-residual-profile-wp1282.sh}"
export OPENMW_PS3_WP1256_EXTRA16_PATCH="${OPENMW_PS3_WP1256_EXTRA16_PATCH:-${repo_root}/overlays/openmw-0.51.0/wp1282-ps3-current-nigeometry-residual-profile.patch}"
export OPENMW_PS3_WP1256_EXTRA16_MARKER="${OPENMW_PS3_WP1256_EXTRA16_MARKER:-OPENMW_PS3_WP1282_NIGEOMETRY_RESIDUAL_PROFILE schema=1}"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1282-current-nigeometry-residual-profile-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1282-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-osg-array-size-construction-profile-wp1281.sh" "$@"
