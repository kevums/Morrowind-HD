#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_RSX_RUNTIME_LIBRARY:?Set OPENMW_PS3_RSX_RUNTIME_LIBRARY to the validated WP-475 archive}"

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_NATIVE_RSX_WP475=1
export OPENMW_PS3_GAME_SHELL_WP470=1
exec bash "${root}/scripts/probe-openmw-game-shell-wp470.sh"
