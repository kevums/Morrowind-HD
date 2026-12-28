#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
output="reports/input/wp1423-hardware-package-v1.log"
[[ ! -e "$output" ]]
python3 tools/package_preview_hardware_wp1423.py 2>&1 | tee "$output"
