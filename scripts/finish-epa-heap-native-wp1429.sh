#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/audit_epa_heap_trace_wp1429.py
bash scripts/link-epa-heap-wp1429.sh
python3 tools/prepare_epa_heap_native_wp1429.py
