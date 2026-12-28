#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
export PS3DEV=/home/kevums/.local/ps3dev-gcc13-da9c7f75
export PS3_HOST_TOOLS=/home/kevums/.local/ps3dev-host-tools-e965e3d8
cd "${root}"
python3 tools/package_preview_hardware_wp1369.py \
    --stage-root artifacts/diagnostics/wp1369-preview-new-game-hardware
