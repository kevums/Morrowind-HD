#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA7_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-dds-16k-stream-buffer-wp1264.sh"
export OPENMW_PS3_WP1256_EXTRA7_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1264-ps3-dds-16k-stream-buffer.patch"
export OPENMW_PS3_WP1256_EXTRA7_MARKER="OPENMW_PS3_WP1264_DDS_STREAM_BUFFER schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1264-dds-16k-stream-buffer-nativepack-v1"
export OPENMW_PS3_WP1256_RAW_NAME="openmw-wp1264-v1-raw.elf"
exec bash "${repo_root}/scripts/build-openmw-shared-bsa-read-phase-timing-wp1263.sh" "$@"
