#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA6_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-shared-bsa-read-phase-timing-wp1263.sh"
export OPENMW_PS3_WP1256_EXTRA6_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1263-ps3-shared-bsa-read-phase-timing.patch"
export OPENMW_PS3_WP1256_EXTRA6_MARKER="OPENMW_PS3_WP1263_SHARED_READ_PHASE schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1263-shared-bsa-read-phase-timing-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1263-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-dds-read-phase-timing-wp1262.sh" "$@"
