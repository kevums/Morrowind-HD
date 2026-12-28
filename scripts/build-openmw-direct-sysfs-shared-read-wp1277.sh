#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA13_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-direct-sysfs-shared-read-wp1277.sh"
export OPENMW_PS3_WP1256_EXTRA13_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1277-ps3-direct-sysfs-shared-read.patch"
export OPENMW_PS3_WP1256_EXTRA13_MARKER="OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1277-direct-sysfs-shared-read-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1277-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-dds-header-shared-phase-wp1275.sh" "$@"
