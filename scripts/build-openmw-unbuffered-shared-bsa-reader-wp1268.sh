#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_EXTRA9_APPLY_SCRIPT="${repo_root}/scripts/apply-openmw-unbuffered-shared-bsa-reader-wp1268.sh"
export OPENMW_PS3_WP1256_EXTRA9_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1268-ps3-unbuffered-shared-bsa-reader.patch"
export OPENMW_PS3_WP1256_EXTRA9_MARKER="OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1268-unbuffered-shared-bsa-reader-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1268-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-small-dds-16k-stream-buffer-wp1266.sh" "$@"
