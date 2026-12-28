#!/usr/bin/env python3
"""Require the WP-929 production WorldLit fragment to render forced fog green."""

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
    present_green = 0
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
            present_green += before[0] <= 64 and before[1] >= 192 and before[2] <= 64
            present_magenta += (
                before[0] >= 192 and before[1] <= 64 and before[2] >= 192
            )
            present_black += max(before) <= 16
            absent_black += bool(after) and max(after) <= 16
            differing += bool(after) and before != after
    green = (
        dimensions_match
        and triangle_pixels > 0
        and present_green * 100 >= triangle_pixels * 95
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
        "visible_with_worldlit_forced_fog_fragment"
        if green
        else "worldlit_fragment_ignored_forced_fog"
        if magenta
        else "worldlit_forced_fog_fragment_eliminated"
        if eliminated
        else "worldlit_forced_fog_fragment_rasterized_black"
        if black
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-929",
        "classification": classification,
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "known_triangle_pixels": triangle_pixels,
        "known_triangle_present_green_pixels": present_green,
        "known_triangle_present_magenta_pixels": present_magenta,
        "known_triangle_present_black_pixels": present_black,
        "known_triangle_absent_black_pixels": absent_black,
        "known_triangle_differing_pixels": differing,
        "runtime_worldlit_vertex_program": "world_lit_branch_free_primary",
        "runtime_worldlit_fragment_program": "world_lit",
        "forced_fog_color": [0.0, 1.0, 0.0, 1.0],
        "forced_fog_start": -1.0,
        "forced_fog_scale": 1.0,
        "visible_with_worldlit_forced_fog_fragment": green,
        "worldlit_fragment_ignored_forced_fog": magenta,
        "worldlit_forced_fog_fragment_rasterized_black": black,
        "worldlit_forced_fog_fragment_eliminated": eliminated,
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": green,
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
