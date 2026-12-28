#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1257-nif-record-class-timing-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1257-v1-raw.elf}"
export OPENMW_PS3_WP1256_EXTRA_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-nif-record-class-timing-wp1257.sh"
export OPENMW_PS3_WP1256_EXTRA_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1257-ps3-nif-record-class-timing.patch"
export OPENMW_PS3_WP1256_EXTRA_MARKER="OPENMW_PS3_WP1257_NIF_RECORD_CLASS schema=1"
exec bash "${repo_root}/scripts/build-openmw-nif-parse-phase-timing-wp1256.sh" "${@}"
