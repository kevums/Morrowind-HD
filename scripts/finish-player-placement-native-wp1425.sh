#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/audit_player_placement_trace_wp1425.py
bash scripts/link-player-placement-wp1425.sh
python3 tools/prepare_player_placement_native_wp1425.py
