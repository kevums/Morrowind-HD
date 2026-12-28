#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 -c 'import json; r=json.load(open("artifacts/diagnostics/wp1368-preview-ui-gate-host-v1/result.json")); assert all(r[k] for k in ("actual_submit_ui_resource_gate", "actual_handle_lookup", "registered_preview_only", "closed_failure_gate_reproduced", "asan_ubsan_passed"))'
python3 tools/compile_opaque_preview_native_wp1368.py \
    --source-root artifacts/diagnostics/wp1368-opaque-preview-source-v2 \
    --host-result artifacts/diagnostics/wp1368-preview-ui-gate-host-v1/result.json \
    --reuse-candidates artifacts/diagnostics/wp1368-opaque-preview-native-objects-v1/compiler-result.json \
    --output-root artifacts/diagnostics/wp1368-opaque-preview-native-objects-v2
python3 tools/build_opaque_preview_native_wp1368.py \
    --compiler-result artifacts/diagnostics/wp1368-opaque-preview-native-objects-v2/compiler-result.json \
    --output-root artifacts/diagnostics/wp1368-opaque-preview-nativepack-v2 \
    --archive-scratch-root /home/kevums/.cache/openmw-ps3/wp1368-opaque-preview-link-v2
expected="$(python3 -c 'import json; print(json.load(open("artifacts/diagnostics/wp1368-opaque-preview-nativepack-v2/candidate-identity.json"))["raw_sha256"])')"
bash scripts/finalize-opaque-preview-native-wp1368.sh \
    artifacts/diagnostics/wp1368-opaque-preview-nativepack-v2 "$expected" \
    | tee artifacts/diagnostics/wp1368-opaque-preview-nativepack-v2/finalize.log
python3 tools/audit_opaque_preview_native_wp1368.py \
    --native artifacts/diagnostics/wp1368-opaque-preview-nativepack-v2/candidate-identity.json \
    --finalize-log artifacts/diagnostics/wp1368-opaque-preview-nativepack-v2/finalize.log \
    --output reports/renderer/wp1368-opaque-preview-native-audit-v2.json
