#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA3_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-nif-buffer-phase-timing-wp1259.sh"
export OPENMW_PS3_WP1256_EXTRA3_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1259-ps3-nif-buffer-phase-timing.patch"
export OPENMW_PS3_WP1256_EXTRA3_MARKER="OPENMW_PS3_WP1259_NIF_BUFFER_PHASE schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1259-nif-buffer-phase-timing-nativepack-v5}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1259-v5-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-nitrishapedata-phase-timing-wp1258.sh" "$@"
