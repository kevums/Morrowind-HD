#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1262_OSG_EXTRA_PATCH="${repo_root}/overlays/openscenegraph-3.6.5/wp1267-ps3-fused-dds-payload-read.patch"
export OPENMW_PS3_WP1262_OSG_EXTRA_MARKER="OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD schema=1"
export OPENMW_PS3_WP1256_OUTPUT_ROOT="${OPENMW_PS3_WP1256_OUTPUT_ROOT:-${repo_root}/artifacts/diagnostics/wp1269-fused-dds-unbuffered-interaction-nativepack-v1}"
export OPENMW_PS3_WP1256_RAW_NAME="${OPENMW_PS3_WP1256_RAW_NAME:-openmw-wp1269-v1-raw.elf}"
exec bash "${repo_root}/scripts/build-openmw-unbuffered-shared-bsa-reader-wp1268.sh" "$@"
