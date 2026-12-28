#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
export OPENMW_PS3_WP1301_OUTPUT_ROOT="${root}/artifacts/diagnostics/wp1312-controller-reconnect-nativepack-v1"
export OPENMW_PS3_WP1301_RAW_NAME=openmw-wp1312-v1-raw.elf
export OPENMW_PS3_WP1312_RELINK_SDL_ARCHIVE="${root}/artifacts/diagnostics/wp1312-connection-id-ppu-v1/libSDL2.a"
python3 - "${root}/reports/input/wp1312-sdl-core-lifetime.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding='utf-8') as report:
    result = json.load(report)
assert result['sdl_core_compiled'] and result['retained_owner_reconnection_passed']
PY
bash "${root}/scripts/build-openmw-weighted-terrain-base-wp1301.sh" "$@"
