#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
export OPENMW_PS3_REPO_ROOT_OVERRIDE="$(realpath "${root}")"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP949"
export OPENMW_PS3_PHYSICAL_LABEL="wp949-v1.80-single-player-sdl-native-display"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/artifacts/diagnostics/wp949-single-player-sdl-native-display-hardware"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="f8087a1f740d0ff767781582fe701bc56fc090e45401c3a24789ce69ca79d92b"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="e1fc394d25ad414b1ff4654ec528b2c4a90a083b2c0d45461e861548cb4fcd43"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="a310a8d8d7af4c5f1e9bdb9e2c0bcb554d3863711b87ef39ff0ee761df721128"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="8fa96ac85d0adabe121d9c1fd93d6517fd1c27efe68920737fc56219ab847ff4"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18625408"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29585"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/tools/stage_physical_sdl_native_display_wp949.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-sdl-native-display-wp949.sh"

exec "${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-video-handoff-wp939.sh"
