#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LABEL="WP1271"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1271-fused-dds-header-read-production-nativepack-v1"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_NAME="openmw-wp1271-production-v1-raw.elf"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LINKED_NAME="openmw-wp1271-production-v1-linked.elf"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_SHA256="099fc6b3d2bc796b3399f5f778f9ac1a172c6fbbdbd03a6f269f70a62f9baa96"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OPD_SIZE="280f98"
exec bash "${repo_root}/scripts/package-openmw-small-dds-16k-stream-buffer-production-nativepack-wp1266.sh"
