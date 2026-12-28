#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
bash scripts/link-composition-order-wp1403.sh
python3 tools/audit_composition_native_wp1403.py
bash scripts/isolate-composition-order-wp1403.sh
python3 tools/verify_composition_order_isolation_wp1403.py \
    --output reports/renderer/wp1403-composition-order-isolation-v1.json
