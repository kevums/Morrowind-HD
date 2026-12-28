#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA4_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-direct-nif-streambuf-read-after-wp1259-wp1260.sh"
export OPENMW_PS3_WP1256_EXTRA4_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1260-ps3-direct-nif-streambuf-read-after-wp1259.patch"
export OPENMW_PS3_WP1256_EXTRA4_MARKER="OPENMW_PS3_WP1260_NIF_DIRECT_READ schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1260-direct-nif-streambuf-read-timing-nativepack-v1"
export OPENMW_PS3_WP1256_RAW_NAME="openmw-wp1260-v1-raw.elf"
exec bash "${repo_root}/scripts/build-openmw-nif-buffer-phase-timing-wp1259.sh" "$@"
