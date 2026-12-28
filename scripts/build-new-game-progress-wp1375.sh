#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/build_new_game_progress_wp1375.py \
    --compiler-result artifacts/diagnostics/wp1375-new-game-native-objects-v2/compiler-result.json \
    --object-audit reports/renderer/wp1375-new-game-objects-audit-v2.json \
    --output artifacts/diagnostics/wp1375-new-game-nativepack-v1 \
    --scratch /home/kevums/.cache/openmw-ps3/wp1375-new-game-link-v1
export OPENMW_PS3_WP1316_OUTPUT_ROOT="$root/artifacts/diagnostics/wp1375-new-game-nativepack-v1"
export OPENMW_PS3_WP1316_RAW_NAME=openmw-wp1375-v1-raw.elf
expected="$(python3 -c 'import json; print(json.load(open("artifacts/diagnostics/wp1375-new-game-nativepack-v1/candidate-identity.json"))["raw_sha256"])')"
bash scripts/finalize-native-particles-wp1316.sh "$expected" \
    | tee artifacts/diagnostics/wp1375-new-game-nativepack-v1/finalize.log
