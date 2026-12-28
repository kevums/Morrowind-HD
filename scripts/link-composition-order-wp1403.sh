#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/build_composition_order_wp1403.py \
    --compiler-result artifacts/diagnostics/wp1403-composition-order-native-objects-v1/compiler-result.json \
    --output artifacts/diagnostics/wp1403-composition-order-nativepack-v1 \
    --scratch /home/kevums/.cache/openmw-ps3/wp1403-composition-order-link-v1
export OPENMW_PS3_WP1316_OUTPUT_ROOT="$root/artifacts/diagnostics/wp1403-composition-order-nativepack-v1"
export OPENMW_PS3_WP1316_RAW_NAME=openmw-wp1403-v1-raw.elf
expected="$(python3 -c 'import json; print(json.load(open("artifacts/diagnostics/wp1403-composition-order-nativepack-v1/candidate-identity.json"))["raw_sha256"])')"
bash scripts/finalize-native-particles-wp1316.sh "$expected" \
    | tee artifacts/diagnostics/wp1403-composition-order-nativepack-v1/finalize.log
