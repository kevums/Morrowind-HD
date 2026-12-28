#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA7_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-dds-logical-io-trace-wp1265.sh"
export OPENMW_PS3_WP1256_EXTRA7_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1265-ps3-dds-logical-io-trace.patch"
export OPENMW_PS3_WP1256_EXTRA7_MARKER="OPENMW_PS3_WP1265_DDS_LOGICAL_READ schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1265-dds-logical-io-trace-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1265-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-shared-bsa-read-phase-timing-wp1263.sh" "$@"
