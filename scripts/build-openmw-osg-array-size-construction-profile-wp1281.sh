#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA15_APPLY_SCRIPT="${OPENMW_PS3_WP1256_EXTRA15_APPLY_SCRIPT:-${repo_root}/scripts/apply-openmw-osg-array-size-construction-profile-wp1281.sh}"
export OPENMW_PS3_WP1256_EXTRA15_PATCH="${OPENMW_PS3_WP1256_EXTRA15_PATCH:-${repo_root}/overlays/openmw-0.51.0/wp1281-ps3-osg-array-size-construction-profile.patch}"
export OPENMW_PS3_WP1256_EXTRA15_MARKER="${OPENMW_PS3_WP1256_EXTRA15_MARKER:-OPENMW_PS3_WP1281_OSG_ARRAY_PROFILE schema=1}"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1281-osg-array-size-construction-profile-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1281-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-current-osg-graph-phase-wp1278.sh" "$@"
