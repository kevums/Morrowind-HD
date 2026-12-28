#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/control_menu_focus_wp1400.py
python3 tools/compile_menu_focus_wp1400.py
bash scripts/link-menu-focus-wp1400.sh
python3 tools/audit_menu_focus_wp1400.py
bash scripts/isolate-menu-focus-wp1400.sh
python3 tools/verify_menu_focus_isolation_wp1400.py \
    --output reports/renderer/wp1400-menu-focus-isolation-v1.json
