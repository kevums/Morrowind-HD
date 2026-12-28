#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_OPENAL_PREFIX:?Set OPENMW_PS3_OPENAL_PREFIX to the WP-445 Cell prefix}"

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_OPENAL_PREFIX
exec bash "${root}/scripts/probe-openmw-mygui-wp440.sh"
