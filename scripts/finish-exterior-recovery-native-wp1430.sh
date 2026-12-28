#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/audit_exterior_recovery_trace_wp1430.py
bash scripts/link-exterior-recovery-wp1430.sh
python3 tools/prepare_exterior_recovery_native_wp1430.py
