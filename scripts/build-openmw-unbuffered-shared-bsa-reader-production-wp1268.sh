#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1266_PRODUCTION_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1268-unbuffered-shared-bsa-reader-production-nativepack-v1"
export OPENMW_PS3_WP1266_PRODUCTION_RAW_NAME="openmw-wp1268-production-v1-raw.elf"
export OPENMW_PS3_WP1266_PRODUCTION_EXTRA_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1268-ps3-unbuffered-shared-bsa-reader-production.patch"
export OPENMW_PS3_WP1266_PRODUCTION_EXTRA_CHECK="File::setUnbuffered(mFile);"
exec bash "${repo_root}/scripts/build-openmw-small-dds-16k-stream-buffer-production-wp1266.sh" "$@"
