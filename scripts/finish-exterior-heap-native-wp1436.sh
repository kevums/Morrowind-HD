#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/audit_exterior_heap_trace_wp1436.py
bash scripts/link-exterior-heap-wp1436.sh
python3 tools/prepare_exterior_heap_native_wp1436.py
