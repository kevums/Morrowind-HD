#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/build_main_stack_wp1428.py
export OPENMW_PS3_WP1316_OUTPUT_ROOT="$root/artifacts/diagnostics/wp1428-main-stack-nativepack-v3"
export OPENMW_PS3_WP1316_RAW_NAME=openmw-wp1428-v3-raw.elf
expected="$(python3 -c 'import json; print(json.load(open("artifacts/diagnostics/wp1428-main-stack-nativepack-v3/candidate-identity.json"))["raw_sha256"])')"
bash scripts/finalize-native-particles-wp1316.sh "$expected" > artifacts/diagnostics/wp1428-main-stack-nativepack-v3/finalize.log 2>&1
