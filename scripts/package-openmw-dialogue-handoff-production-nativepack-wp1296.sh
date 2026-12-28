#!/usr/bin/env bash
set -euo pipefail
repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LABEL="WP1296"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1296-dialogue-handoff-production-nativepack-v1"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_NAME="openmw-wp1296-production-v1-raw.elf"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LINKED_NAME="openmw-wp1296-production-v1-linked.elf"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_SHA256="ecfb44a3a6d25497523efc5cd981d9c16332f5f01f3a4ac86c5b4d5573862fb2"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OPD_SIZE="280f98"
exec bash "${repo_root}/scripts/package-openmw-small-dds-16k-stream-buffer-production-nativepack-wp1266.sh"
