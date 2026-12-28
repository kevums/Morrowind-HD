#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/audit_bullet_sweep_trace_wp1427.py
bash scripts/link-bullet-sweep-wp1427.sh
python3 tools/prepare_bullet_sweep_native_wp1427.py
