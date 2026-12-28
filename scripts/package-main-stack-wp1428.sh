#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
output="reports/input/wp1428-hardware-package-v1.log"
[[ ! -e "$output" ]]
python3 tools/package_main_stack_wp1428.py 2>&1 | tee "$output"
python3 tools/audit_main_stack_package_wp1428.py 2>&1 | tee reports/input/wp1428-hardware-audit-v1.out
