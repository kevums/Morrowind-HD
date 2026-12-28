#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_RSX_RUNTIME_LIBRARY:?Set OPENMW_PS3_RSX_RUNTIME_LIBRARY to the validated WP-480 archive}"
: "${OPENMW_PS3_SDL2_EXTERNAL_RSX_PREFIX:?Set OPENMW_PS3_SDL2_EXTERNAL_RSX_PREFIX to the validated WP-480 prefix}"

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_FRAME_LIFECYCLE_WP480=1
export OPENMW_PS3_NATIVE_RSX_WP475=1
export OPENMW_PS3_GAME_SHELL_WP470=1
exec bash "${root}/scripts/probe-openmw-components-wp465.sh"
