#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LABEL="WP1277"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OUTPUT_ROOT="${repo_root}/artifacts/diagnostics/wp1277-direct-sysfs-shared-read-production-nativepack-v1"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_NAME="openmw-wp1277-production-v1-raw.elf"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_LINKED_NAME="openmw-wp1277-production-v1-linked.elf"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_RAW_SHA256="2dce40667b08a94bcc265f5eacb85f848bcf397cc67bab228dd0609698d9102d"
export OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OPD_SIZE="280fc8"
exec bash "${repo_root}/scripts/package-openmw-small-dds-16k-stream-buffer-production-nativepack-wp1266.sh"
