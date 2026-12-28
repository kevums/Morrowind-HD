#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA11_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-dds-nested-trace-cost-wp1273.sh"
export OPENMW_PS3_WP1256_EXTRA11_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1273-ps3-dds-nested-trace-cost.patch"
export OPENMW_PS3_WP1256_EXTRA11_MARKER="OPENMW_PS3_WP1273_DDS_NESTED_TRACE_COST schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1273-dds-nested-trace-cost-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1273-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-dds-logical-trace-cost-wp1272.sh" "$@"
