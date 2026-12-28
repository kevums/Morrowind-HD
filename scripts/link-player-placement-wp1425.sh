#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/build_player_placement_trace_wp1425.py
export OPENMW_PS3_WP1316_OUTPUT_ROOT="$root/artifacts/diagnostics/wp1425-player-placement-nativepack-v1"
export OPENMW_PS3_WP1316_RAW_NAME=openmw-wp1425-v1-raw.elf
expected="$(python3 -c 'import json; print(json.load(open("artifacts/diagnostics/wp1425-player-placement-nativepack-v1/candidate-identity.json"))["raw_sha256"])')"
bash scripts/finalize-native-particles-wp1316.sh "$expected" \
    > artifacts/diagnostics/wp1425-player-placement-nativepack-v1/finalize.log 2>&1
