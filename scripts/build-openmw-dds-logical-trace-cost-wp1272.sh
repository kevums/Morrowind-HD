#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA10_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-dds-logical-trace-cost-wp1272.sh"
export OPENMW_PS3_WP1256_EXTRA10_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1272-ps3-dds-logical-trace-cost.patch"
export OPENMW_PS3_WP1256_EXTRA10_MARKER="OPENMW_PS3_WP1272_DDS_LOGICAL_TRACE_COST schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1272-dds-logical-trace-cost-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1272-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-fused-dds-header-read-wp1271.sh" "$@"
