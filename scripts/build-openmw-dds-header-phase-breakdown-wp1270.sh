#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1262_OSG_EXTRA2_PATCH="${repo_root}/overlays/openscenegraph-3.6.5/wp1270-ps3-dds-header-phase-breakdown.patch"
export OPENMW_PS3_WP1262_OSG_EXTRA2_MARKER="OPENMW_PS3_WP1270_DDS_HEADER_PHASE schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1270-dds-header-phase-breakdown-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1270-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-fused-dds-unbuffered-interaction-wp1269.sh" "$@"
