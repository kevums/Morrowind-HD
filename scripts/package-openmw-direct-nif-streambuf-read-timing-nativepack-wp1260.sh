#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
export OPENMW_PS3_WP1256_PACKAGE_LABEL="WP1260"
export OPENMW_PS3_WP1256_PACKAGE_OUTPUT="${repo_root}/artifacts/diagnostics/wp1260-direct-nif-streambuf-read-timing-nativepack-v1"
export OPENMW_PS3_WP1256_PACKAGE_RAW_NAME="openmw-wp1260-v1-raw.elf"
export OPENMW_PS3_WP1256_PACKAGE_LINKED_NAME="openmw-wp1260-v1-linked.elf"
export OPENMW_PS3_WP1256_PACKAGE_CONTROL_ELF="${repo_root}/artifacts/diagnostics/wp1259-nif-buffer-phase-timing-nativepack-v5/openmw-wp1259-v5-raw.elf"
export OPENMW_PS3_WP1256_PACKAGE_RAW_SHA256="0baa274ed2652c105bd8b396da91602eb10a9dacbfbb694cab13673a8027e7ae"
export OPENMW_PS3_WP1256_PACKAGE_CONTROL_SHA256="c2cd7f467095e1e87a96073a90c94726fd3fafa839f30db77b5a9bc464739519"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA_MARKER="OPENMW_PS3_WP1257_NIF_RECORD_CLASS schema=1"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA2_MARKER="OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE schema=1"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA3_MARKER="OPENMW_PS3_WP1259_NIF_BUFFER_PHASE schema=1"
export OPENMW_PS3_WP1256_PACKAGE_EXTRA4_MARKER="OPENMW_PS3_WP1260_NIF_DIRECT_READ schema=1"
export OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="280e78"
exec bash "${repo_root}/scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
