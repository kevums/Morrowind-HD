#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
output="reports/input/wp1425-hardware-package-v1.log"
[[ ! -e "$output" ]]
python3 tools/package_player_placement_wp1425.py 2>&1 | tee "$output"
python3 tools/audit_player_placement_package_wp1425.py 2>&1 | tee reports/input/wp1425-hardware-audit-v1.out
