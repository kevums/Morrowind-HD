#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1269_OSG_EXTRA_PATCH="${repo_root}/overlays/openscenegraph-3.6.5/wp1271-ps3-fused-dds-header-read-production.patch"
export OPENMW_PS3_WP1269_OSG_EXTRA_CHECK='unsigned char ps3HeaderBytes[4 + sizeof(ddsd)];'
export OPENMW_PS3_WP1266_PRODUCTION_EXTRA2_PATCH="${repo_root}/overlays/openmw-0.51.0/wp1277-ps3-direct-sysfs-shared-read-production.patch"
export OPENMW_PS3_WP1266_PRODUCTION_EXTRA2_CHECK='File::readUnbufferedNative(mFile, destination, count);'
export OPENMW_PS3_WP1269_PRODUCTION_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1277-direct-sysfs-shared-read-production-nativepack-v1"
export OPENMW_PS3_WP1269_PRODUCTION_RAW_NAME="openmw-wp1277-production-v1-raw.elf"
exec bash "${repo_root}/scripts/build-openmw-fused-dds-unbuffered-interaction-production-wp1269.sh" "$@"
