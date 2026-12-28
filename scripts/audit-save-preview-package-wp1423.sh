#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
output="reports/input/wp1423-hardware-audit-v1.out"
[[ ! -e "$output" ]]
python3 tools/audit_preview_hardware_wp1423.py 2>&1 | tee "$output"
