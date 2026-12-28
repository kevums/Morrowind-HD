#!/usr/bin/env python3
"""Compare WP-910 WorldLit lighting against WP-911 constant COLOR0."""

from __future__ import annotations

import argparse
import hashlib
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


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(worldlit_path: Path, constant_color0_path: Path) -> dict[str, object]:
    width, height, worldlit = read_ppm(worldlit_path)
    other_width, other_height, constant_color0 = read_ppm(constant_color0_path)
    dimensions_match = (width, height) == (other_width, other_height)
    triangle = (
        ((-0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.0 + 1.0) * width * 0.5, (1.0 - 0.28) * height * 0.5),
    )
    triangle_pixels = 0
    triangle_differing = 0
    worldlit_triangle_black = 0
    constant_color0_triangle_magenta = 0
    black_to_magenta = 0
    outside_differing = 0
    for index in range(min(width * height, other_width * other_height)):
        x = index % width
        y = index // width
        offset = index * 3
        before = worldlit[offset : offset + 3]
        after = constant_color0[offset : offset + 3]
        inside = _inside_triangle(x + 0.5, y + 0.5, *triangle)
        if inside:
            triangle_pixels += 1
            triangle_differing += before != after
            before_black = max(before) <= 8
            after_magenta = after[0] >= 248 and after[1] <= 8 and after[2] >= 248
            worldlit_triangle_black += before_black
            constant_color0_triangle_magenta += after_magenta
            black_to_magenta += before_black and after_magenta
        else:
            outside_differing += before != after
    passed = (
        dimensions_match
        and triangle_pixels > 0
        and triangle_differing == triangle_pixels
        and outside_differing == 0
        and worldlit_triangle_black * 100 >= triangle_pixels * 95
        and constant_color0_triangle_magenta * 100 >= triangle_pixels * 95
        and black_to_magenta * 100 >= triangle_pixels * 95
    )
    return {
        "schema_version": 1,
        "work_package": "WP-911",
        "classification": (
            "worldlit_vertex_color_input_or_lighting_isolated"
            if passed else "inconclusive"
        ),
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "expected_triangle_vertices_pixels": [list(point) for point in triangle],
        "triangle_pixels": triangle_pixels,
        "triangle_differing_pixels": triangle_differing,
        "worldlit_triangle_black_pixels": worldlit_triangle_black,
        "constant_color0_triangle_magenta_pixels": constant_color0_triangle_magenta,
        "black_to_magenta_triangle_pixels": black_to_magenta,
        "outside_triangle_differing_pixels": outside_differing,
        "worldlit_present_sha256": sha256(worldlit_path),
        "constant_color0_present_sha256": sha256(constant_color0_path),
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": passed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worldlit", type=Path, required=True)
    parser.add_argument("--constant-color0", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.worldlit, args.constant_color0)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
