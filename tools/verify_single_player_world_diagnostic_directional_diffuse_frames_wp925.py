#!/usr/bin/env python3
"""Classify the WP-925 WorldLit directional-diffuse framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_triangle_frames_wp907 import (
        _inside_triangle,
        verify as verify_wp907,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
        _inside_triangle,
        verify as verify_wp907,
    )

try:
    from verify_remote_actor_ab_frames_wp898 import read_ppm
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import read_ppm


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp907(present_path, absent_path)
    inherited = str(result["classification"])
    width, height, present = read_ppm(present_path)
    absent_width, absent_height, absent = read_ppm(absent_path)
    dimensions_match = (width, height) == (absent_width, absent_height)
    triangle = (
        ((-0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.0 + 1.0) * width * 0.5, (1.0 - 0.28) * height * 0.5),
    )
    box = result.get("diagnostic_target_box", {})
    left = int(box.get("x", 0))
    top = int(box.get("y", 0))
    right = left + int(box.get("width", 0))
    bottom = top + int(box.get("height", 0))
    inside_pixels = 0
    inside_white = 0
    inside_changed = 0
    inside_absent_black = 0
    if dimensions_match:
        for y in range(top, bottom):
            for x in range(left, right):
                if not _inside_triangle(x + 0.5, y + 0.5, *triangle):
                    continue
                inside_pixels += 1
                offset = (y * width + x) * 3
                before = present[offset : offset + 3]
                after = absent[offset : offset + 3]
                inside_white += min(before) >= 192
                inside_changed += before != after
                inside_absent_black += max(after) <= 8
    visible_white = (
        dimensions_match
        and inside_pixels > 0
        and inside_white * 100 >= inside_pixels * 95
        and inside_changed * 100 >= inside_pixels * 95
        and inside_absent_black * 100 >= inside_pixels * 95
    )
    rasterized_black = (
        inherited == "known_single_player_diagnostic_triangle_rasterized_black"
    )
    eliminated = (
        inherited == "known_single_player_diagnostic_triangle_eliminated"
    )
    classification = (
        "visible_with_worldlit_directional_diffuse_vertex_color"
        if visible_white
        else "worldlit_directional_diffuse_vertex_color_rasterized_black"
        if rasterized_black
        else "worldlit_directional_diffuse_vertex_color_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-925",
            "inherited_wp907_classification": inherited,
            "classification": classification,
            "dimensions_match": dimensions_match,
            "visible_with_known_single_player_diagnostic_triangle": False,
            "visible_with_worldlit_directional_diffuse_vertex_color": visible_white,
            "worldlit_directional_diffuse_vertex_color_rasterized": (
                visible_white or rasterized_black
            ),
            "worldlit_directional_diffuse_vertex_color_rasterized_black": (
                rasterized_black
            ),
            "worldlit_directional_diffuse_vertex_color_eliminated": eliminated,
            "directional_diffuse_expected_color": [255, 255, 255],
            "directional_diffuse_inside_pixels": inside_pixels,
            "directional_diffuse_inside_white_pixels": inside_white,
            "directional_diffuse_inside_changed_pixels": inside_changed,
            "directional_diffuse_inside_absent_black_pixels": inside_absent_black,
            "ordinary_single_player_owner_world_visible": False,
            "physical_ps3_evidence": False,
            "passed": visible_white or rasterized_black,
        }
    )
    return result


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
