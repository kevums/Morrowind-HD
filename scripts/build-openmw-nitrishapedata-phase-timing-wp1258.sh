#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA2_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-nitrishapedata-phase-timing-wp1258.sh"
export OPENMW_PS3_WP1256_EXTRA2_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1258-ps3-nitrishapedata-phase-timing.patch"
export OPENMW_PS3_WP1256_EXTRA2_MARKER="OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1258-nitrishapedata-phase-timing-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1258-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-nif-record-class-timing-wp1257.sh" "$@"
