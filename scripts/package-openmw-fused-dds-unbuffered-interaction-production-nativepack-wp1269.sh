#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LABEL="WP1269"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1269-fused-dds-unbuffered-interaction-production-nativepack-v1"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_NAME="openmw-wp1269-production-v1-raw.elf"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LINKED_NAME="openmw-wp1269-production-v1-linked.elf"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_SHA256="60236140787b35f3530b0e3de91aa573c9fb125e73c886ce241fa4113cac1ba3"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OPD_SIZE="280f80"
exec bash "${repo_root}/scripts/package-openmw-small-dds-16k-stream-buffer-production-nativepack-wp1266.sh"
