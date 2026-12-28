#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA8_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-small-dds-16k-stream-buffer-wp1266.sh"
export OPENMW_PS3_WP1256_EXTRA8_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1266-ps3-small-dds-16k-stream-buffer.patch"
export OPENMW_PS3_WP1256_EXTRA8_MARKER="OPENMW_PS3_WP1266_SMALL_DDS_STREAM_BUFFER schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1266-small-dds-16k-stream-buffer-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1266-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-dds-logical-io-trace-wp1265.sh" "$@"
