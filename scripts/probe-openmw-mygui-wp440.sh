#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_MYGUI_PREFIX:?Set OPENMW_PS3_MYGUI_PREFIX to the WP-440 Cell prefix}"

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_MYGUI_PREFIX
exec bash "${root}/scripts/probe-openmw-boost-wp435.sh"
