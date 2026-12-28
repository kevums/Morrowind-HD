#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
output="reports/input/wp1432-hardware-package-v1.log"
[[ ! -e "$output" ]]
python3 tools/package_exterior_heap_wp1432.py 2>&1 | tee "$output"
python3 tools/audit_exterior_heap_package_wp1432.py 2>&1 | tee reports/input/wp1432-hardware-audit-v1.out
