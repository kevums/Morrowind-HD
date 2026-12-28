#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/check_save_preview_budget_v3_wp1422.py
python3 tools/check_save_preview_budget_edges_v3_wp1422.py
python3 tools/compile_save_preview_budget_v2_wp1422.py
python3 tools/audit_save_preview_budget_v2_wp1422.py
bash scripts/link-save-preview-budget-v2-wp1422.sh
python3 tools/prepare_save_preview_budget_native_v2_wp1422.py
