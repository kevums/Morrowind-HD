#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1269_OSG_EXTRA_PATCH="${repo_root}/overlays/openscenegraph-3.6.5/wp1271-ps3-fused-dds-header-read-production.patch"
export OPENMW_PS3_WP1269_OSG_EXTRA_CHECK='unsigned char ps3HeaderBytes[4 + sizeof(ddsd)];'
export OPENMW_PS3_WP1269_PRODUCTION_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1271-fused-dds-header-read-production-nativepack-v1"
export OPENMW_PS3_WP1269_PRODUCTION_RAW_NAME="openmw-wp1271-production-v1-raw.elf"
exec bash "${repo_root}/scripts/build-openmw-fused-dds-unbuffered-interaction-production-wp1269.sh" "$@"
