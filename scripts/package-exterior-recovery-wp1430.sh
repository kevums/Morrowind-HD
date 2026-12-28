#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
output="reports/input/wp1430-hardware-package-v1.log"
[[ ! -e "$output" ]]
python3 tools/package_exterior_recovery_wp1430.py 2>&1 | tee "$output"
python3 tools/audit_exterior_recovery_package_wp1430.py 2>&1 | tee reports/input/wp1430-hardware-audit-v1.out
