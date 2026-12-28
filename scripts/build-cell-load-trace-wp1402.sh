#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/control_cell_load_trace_wp1402.py
python3 tools/compile_cell_load_trace_wp1402.py
bash scripts/link-cell-load-trace-wp1402.sh
python3 tools/audit_cell_load_trace_wp1402.py
bash scripts/isolate-cell-load-trace-wp1402.sh
python3 tools/verify_cell_load_trace_isolation_wp1402.py \
    --output reports/renderer/wp1402-cell-load-trace-isolation-v1.json
