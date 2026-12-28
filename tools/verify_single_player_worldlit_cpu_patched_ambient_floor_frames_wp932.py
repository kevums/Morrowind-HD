#!/usr/bin/env python3
"""Require WP-932's CPU-patched ambient floor to make production white."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_remote_actor_ab_frames_wp898 import read_ppm
    from verify_single_player_world_diagnostic_triangle_frames_wp907 import (
        _inside_triangle,
    )
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import read_ppm
    from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
        _inside_triangle,
    )


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    width, height, present = read_ppm(present_path)
    absent_width, absent_height, absent = read_ppm(absent_path)
    dimensions_match = (width, height) == (absent_width, absent_height)
    points = (
        ((-0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.0 + 1.0) * width * 0.5, (1.0 - 0.28) * height * 0.5),
    )
    triangle_pixels = 0
    present_white = 0
    present_magenta = 0
    present_black = 0
    absent_black = 0
    differing = 0
    for y in range(height):
        for x in range(width):
            if not _inside_triangle(x + 0.5, y + 0.5, *points):
                continue
            triangle_pixels += 1
            offset = (y * width + x) * 3
            before = present[offset : offset + 3]
            after = absent[offset : offset + 3] if dimensions_match else b""
            present_white += min(before) >= 192
            present_magenta += (
                before[0] >= 192 and before[1] <= 64 and before[2] >= 192
            )
            present_black += max(before) <= 16
            absent_black += bool(after) and max(after) <= 16
            differing += bool(after) and before != after
    white = (
        dimensions_match
        and triangle_pixels > 0
        and present_white * 100 >= triangle_pixels * 95
        and absent_black * 100 >= triangle_pixels * 95
        and differing * 100 >= triangle_pixels * 95
    )
    magenta = (
        dimensions_match
        and triangle_pixels > 0
        and present_magenta * 100 >= triangle_pixels * 95
    )
    black = (
        dimensions_match
        and triangle_pixels > 0
        and present_black * 100 >= triangle_pixels * 95
        and absent_black * 100 >= triangle_pixels * 95
    )
    eliminated = dimensions_match and present == absent
    classification = (
        "visible_with_cpu_patched_ambient_floor_fragment"
        if white
        else "cpu_patched_ambient_floor_not_visible"
        if magenta
        else "cpu_patched_ambient_floor_fragment_eliminated"
        if eliminated
        else "cpu_patched_ambient_floor_fragment_rasterized_black"
        if black
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-932",
        "classification": classification,
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "known_triangle_pixels": triangle_pixels,
        "known_triangle_present_white_pixels": present_white,
        "known_triangle_present_magenta_pixels": present_magenta,
        "known_triangle_present_black_pixels": present_black,
        "known_triangle_absent_black_pixels": absent_black,
        "known_triangle_differing_pixels": differing,
        "runtime_worldlit_vertex_program": "world_lit_branch_free_primary",
        "runtime_worldlit_fragment_program": "world_lit",
        "fragment_constant_path": "epoch_cpu_patch",
        "powerpc_sync_before_bind": True,
        "vertex_lighting_color": "magenta",
        "forced_fragment_ambient_floor": [0.0, 1.0, 0.0, 1.0],
        "expected_production_fragment_color": "white",
        "texcoord1_dependency": False,
        "visible_with_cpu_patched_ambient_floor_fragment": white,
        "cpu_patched_ambient_floor_not_visible": magenta,
        "cpu_patched_ambient_floor_fragment_rasterized_black": black,
        "cpu_patched_ambient_floor_fragment_eliminated": eliminated,
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": white,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--present", type=Path, required=True)
    parser.add_argument("--absent", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.present, args.absent)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
