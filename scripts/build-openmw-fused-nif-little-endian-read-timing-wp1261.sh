#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA4_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-fused-nif-little-endian-read-after-wp1259-wp1261.sh"
export OPENMW_PS3_WP1256_EXTRA4_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1261-ps3-fused-nif-little-endian-read-after-wp1259.patch"
export OPENMW_PS3_WP1256_EXTRA4_MARKER="OPENMW_PS3_WP1261_NIF_FUSED_LE_READ schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1261-fused-nif-little-endian-read-timing-nativepack-v3}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1261-v3-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-nif-buffer-phase-timing-wp1259.sh" "$@"
