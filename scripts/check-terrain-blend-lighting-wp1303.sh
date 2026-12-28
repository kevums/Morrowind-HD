#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
python3 "${root}/tools/check_terrain_blend_shader_wp1303.py" \
    --output "${root}/artifacts/diagnostics/wp1303-terrain-blend-shader-check-v2"
python3 "${root}/tools/check_nearby_census_ppu_wp1299.py" \
    --build /home/kevums/.cache/openmw-ps3/wp932-rsx --unit RsxNativeWorldBackend
