#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_PACKAGE_LABEL="WP1262"
export OPENMW_PS3_WP1256_PACKAGE_OUTPUT="${repo_root}/artifacts/diagnostics/wp1262-dds-read-phase-timing-nativepack-v1"
export OPENMW_PS3_WP1256_PACKAGE_RAW_NAME="openmw-wp1262-v1-raw.elf"
export OPENMW_PS3_WP1256_PACKAGE_LINKED_NAME="openmw-wp1262-v1-linked.elf"
export OPENMW_PS3_WP1256_PACKAGE_CONTROL_ELF="${repo_root}/artifacts/diagnostics/wp1261-fused-nif-little-endian-read-timing-nativepack-v3/openmw-wp1261-v3-raw.elf"
export OPENMW_PS3_WP1256_PACKAGE_RAW_SHA256="db8f2b4c56f9c26d3049b7c14760d72720c63de3a33c07b350291e502f518a06"
export OPENMW_PS3_WP1256_PACKAGE_CONTROL_SHA256="ab279fcf9533eba6a7e169a803666b42d25d844460fe417740508cb4f7576e01"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA_MARKER="OPENMW_PS3_WP1257_NIF_RECORD_CLASS schema=1"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA2_MARKER="OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE schema=1"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA3_MARKER="OPENMW_PS3_WP1259_NIF_BUFFER_PHASE schema=1"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA4_MARKER="OPENMW_PS3_WP1261_NIF_FUSED_LE_READ schema=1"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA5_MARKER="OPENMW_PS3_WP1262_DDS_READ_PHASE schema=1"
export OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="280ff8"
exec bash "${repo_root}/scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
