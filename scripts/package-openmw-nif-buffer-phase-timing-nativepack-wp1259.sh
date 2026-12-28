#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_PACKAGE_LABEL="WP1259"
export OPENMW_PS3_WP1256_PACKAGE_OUTPUT="${repo_root}/artifacts/diagnostics/wp1259-nif-buffer-phase-timing-nativepack-v5"
export OPENMW_PS3_WP1256_PACKAGE_RAW_NAME="openmw-wp1259-v5-raw.elf"
export OPENMW_PS3_WP1256_PACKAGE_LINKED_NAME="openmw-wp1259-v5-linked.elf"
export OPENMW_PS3_WP1256_PACKAGE_CONTROL_ELF="${repo_root}/artifacts/diagnostics/wp1258-nitrishapedata-phase-timing-nativepack-v1/openmw-wp1258-v1-raw.elf"
export OPENMW_PS3_WP1256_PACKAGE_RAW_SHA256="c2cd7f467095e1e87a96073a90c94726fd3fafa839f30db77b5a9bc464739519"
export OPENMW_PS3_WP1256_PACKAGE_CONTROL_SHA256="b6f1218b0ab62af567b503188455c44ec4adb518179de95d6f53db012c3e2306"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA_MARKER="OPENMW_PS3_WP1257_NIF_RECORD_CLASS schema=1"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA2_MARKER="OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE schema=1"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA3_MARKER="OPENMW_PS3_WP1259_NIF_BUFFER_PHASE schema=1"
export OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="280e78"
exec bash "${repo_root}/scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
