#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA14_APPLY_SCRIPT="${OPENMW_PS3_WP1256_EXTRA14_APPLY_SCRIPT:-${repo_root}/scripts/apply-openmw-current-osg-graph-phase-wp1278.sh}"
export OPENMW_PS3_WP1256_EXTRA14_PATCH="${OPENMW_PS3_WP1256_EXTRA14_PATCH:-${repo_root}/overlays/openmw-0.51.0/wp1278-ps3-current-osg-graph-phase.patch}"
export OPENMW_PS3_WP1256_EXTRA14_MARKER="${OPENMW_PS3_WP1256_EXTRA14_MARKER:-OPENMW_PS3_WP1278_CURRENT_OSG_GRAPH_PHASE schema=1}"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1278-current-osg-graph-phase-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1278-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-direct-sysfs-shared-read-wp1277.sh" "$@"
