#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_SQLITE_PREFIX:?Set OPENMW_PS3_SQLITE_PREFIX to the WP-455 Cell prefix}"

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_GAME_SHELL_WP470=1
exec bash "${root}/scripts/probe-openmw-components-wp465.sh"
