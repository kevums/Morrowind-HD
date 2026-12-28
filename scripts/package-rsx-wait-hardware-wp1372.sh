#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/package_rsx_wait_hardware_wp1372.py \
    | tee reports/input/wp1372-hardware-package-v1.log
python3 tools/audit_hardware_package_wp1372.py
