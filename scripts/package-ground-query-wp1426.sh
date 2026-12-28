#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
output="reports/input/wp1426-hardware-package-v1.log"
[[ ! -e "$output" ]]
python3 tools/package_ground_query_wp1426.py 2>&1 | tee "$output"
python3 tools/audit_ground_query_package_wp1426.py 2>&1 | tee reports/input/wp1426-hardware-audit-v1.out
