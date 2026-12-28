#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/control_composition_order_wp1403.py
python3 tools/compile_composition_order_wp1403.py
