#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1262_OSG_EXTRA4_PATCH="${repo_root}/overlays/openscenegraph-3.6.5/wp1274-ps3-fused-payload-trace-cost.patch"
export OPENMW_PS3_WP1262_OSG_EXTRA4_MARKER="OPENMW_PS3_WP1274_FUSED_PAYLOAD_TRACE_COST schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1274-fused-payload-trace-cost-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1274-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-dds-nested-trace-cost-wp1273.sh" "$@"
