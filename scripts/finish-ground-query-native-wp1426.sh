#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/audit_ground_query_trace_wp1426.py
bash scripts/link-ground-query-wp1426.sh
python3 tools/prepare_ground_query_native_wp1426.py
