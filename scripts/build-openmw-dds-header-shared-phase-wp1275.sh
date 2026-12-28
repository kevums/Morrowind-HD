#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA12_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-dds-header-shared-phase-wp1275.sh"
export OPENMW_PS3_WP1256_EXTRA12_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1275-ps3-dds-header-shared-phase.patch"
export OPENMW_PS3_WP1256_EXTRA12_MARKER="OPENMW_PS3_WP1275_DDS_HEADER_SHARED_PHASE schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1275-dds-header-shared-phase-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1275-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-fused-payload-trace-cost-wp1274.sh" "$@"
