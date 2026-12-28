#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA13_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-exact-dds-header-stream-wp1276.sh"
export OPENMW_PS3_WP1256_EXTRA13_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1276-ps3-exact-dds-header-stream.patch"
export OPENMW_PS3_WP1256_EXTRA13_MARKER="OPENMW_PS3_WP1276_EXACT_DDS_HEADER_STREAM schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1276-exact-dds-header-stream-nativepack-v1"
export OPENMW_PS3_WP1256_RAW_NAME="openmw-wp1276-v1-raw.elf"
exec bash "${repo_root}/scripts/build-openmw-dds-header-shared-phase-wp1275.sh" "$@"
