#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/compile_opaque_preview_native_wp1368.py \
    --source-root artifacts/diagnostics/wp1368-opaque-preview-source-v1 \
    --host-result artifacts/diagnostics/wp1368-opaque-preview-host-v2/result.json \
    --output-root artifacts/diagnostics/wp1368-opaque-preview-native-objects-v1
python3 tools/build_opaque_preview_native_wp1368.py \
    --compiler-result artifacts/diagnostics/wp1368-opaque-preview-native-objects-v1/compiler-result.json \
    --output-root artifacts/diagnostics/wp1368-opaque-preview-nativepack-v1 \
    --archive-scratch-root /home/kevums/.cache/openmw-ps3/wp1368-opaque-preview-link-v1
expected="$(python3 -c 'import json; print(json.load(open("artifacts/diagnostics/wp1368-opaque-preview-nativepack-v1/candidate-identity.json"))["raw_sha256"])')"
bash scripts/finalize-opaque-preview-native-wp1368.sh \
    artifacts/diagnostics/wp1368-opaque-preview-nativepack-v1 "$expected" \
    | tee artifacts/diagnostics/wp1368-opaque-preview-nativepack-v1/finalize.log
python3 tools/audit_opaque_preview_native_wp1368.py \
    --native artifacts/diagnostics/wp1368-opaque-preview-nativepack-v1/candidate-identity.json \
    --finalize-log artifacts/diagnostics/wp1368-opaque-preview-nativepack-v1/finalize.log \
    --output reports/renderer/wp1368-opaque-preview-native-audit-v1.json
