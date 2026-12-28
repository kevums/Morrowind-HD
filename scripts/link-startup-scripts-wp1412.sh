#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/build_startup_scripts_wp1412.py \
    --compiler-result artifacts/diagnostics/wp1412-startup-scripts-native-objects-v1/compiler-result.json \
    --output artifacts/diagnostics/wp1412-startup-scripts-nativepack-v2 \
    --scratch /home/kevums/.cache/openmw-ps3/wp1412-startup-scripts-link-v2
export OPENMW_PS3_WP1316_OUTPUT_ROOT="$root/artifacts/diagnostics/wp1412-startup-scripts-nativepack-v2"
export OPENMW_PS3_WP1316_RAW_NAME=openmw-wp1412-v1-raw.elf
expected="$(python3 -c 'import json; print(json.load(open("artifacts/diagnostics/wp1412-startup-scripts-nativepack-v2/candidate-identity.json"))["raw_sha256"])')"
bash scripts/finalize-native-particles-wp1316.sh "$expected" \
    | tee artifacts/diagnostics/wp1412-startup-scripts-nativepack-v2/finalize.log
