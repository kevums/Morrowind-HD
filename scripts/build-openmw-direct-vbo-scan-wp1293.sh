#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
export OPENMW_PS3_WP1289_OUTPUT_ROOT="${root}/artifacts/diagnostics/wp1293-direct-vbo-scan-nativepack-v1"
export OPENMW_PS3_WP1289_RAW_NAME="openmw-wp1293-v1-raw.elf"
export OPENMW_PS3_WP1289_CANDIDATE_PATCH="${root}/overlays/openscenegraph-3.6.5/wp1293-ps3-direct-vbo-array-scan.patch"
exec bash "${root}/scripts/build-openmw-osg-setter-subphase-profile-wp1289.sh" "$@"
