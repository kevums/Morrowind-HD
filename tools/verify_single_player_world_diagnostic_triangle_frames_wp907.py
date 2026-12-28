#!/usr/bin/env python3
"""Classify the WP-907 known-triangle single-player framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_bounds_frames_wp906 import (
        verify as verify_wp906,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_bounds_frames_wp906 import (
        verify as verify_wp906,
    )

try:
    from verify_remote_actor_ab_frames_wp898 import read_ppm
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import read_ppm


def _inside_triangle(
    x: float,
    y: float,
    first: tuple[float, float],
    second: tuple[float, float],
    third: tuple[float, float],
) -> bool:
    def edge(
        point: tuple[float, float],
        left: tuple[float, float],
        right: tuple[float, float],
    ) -> float:
        return (point[0] - right[0]) * (left[1] - right[1]) - (
            left[0] - right[0]
        ) * (point[1] - right[1])

    point = (x, y)
    values = (
        edge(point, first, second),
        edge(point, second, third),
        edge(point, third, first),
    )
    return not (any(value < 0 for value in values) and any(value > 0 for value in values))


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp906(present_path, absent_path)
    inherited = str(result["classification"])
    visible = inherited == "visible_with_diagnostic_single_player_bounds_transform"
    width, height, present = read_ppm(present_path)
    _, _, absent = read_ppm(absent_path)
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
    inside_present_black = 0
    outside_pixels = 0
    outside_present_nonblack = 0
    absent_target_black = 0
    target_pixels = max(0, right - left) * max(0, bottom - top)
    for y in range(top, bottom):
        for x in range(left, right):
            offset = (y * width + x) * 3
            before = present[offset : offset + 3]
            after = absent[offset : offset + 3]
            absent_target_black += max(after) <= 8
            if _inside_triangle(x + 0.5, y + 0.5, *triangle):
                inside_pixels += 1
                inside_present_black += max(before) <= 8
            else:
                outside_pixels += 1
                outside_present_nonblack += max(before) > 8
    rasterized_black = (
        not visible
        and inside_pixels > 0
        and outside_pixels > 0
        and inside_present_black * 100 >= inside_pixels * 95
        and outside_present_nonblack * 100 >= outside_pixels * 95
        and absent_target_black * 100 >= target_pixels * 95
    )
    eliminated = (
        inherited == "diagnostic_single_player_bounds_transform_eliminated"
        and not rasterized_black
    )
    classification = (
        "visible_with_known_single_player_diagnostic_triangle"
        if visible
        else "known_single_player_diagnostic_triangle_rasterized_black"
        if rasterized_black
        else "known_single_player_diagnostic_triangle_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-907",
            "inherited_wp906_classification": inherited,
            "classification": classification,
            "visible_with_diagnostic_single_player_bounds_transform": False,
            "visible_with_known_single_player_diagnostic_triangle": visible,
            "known_single_player_diagnostic_triangle_rasterized": (
                visible or rasterized_black
            ),
            "known_single_player_diagnostic_triangle_rasterized_black": (
                rasterized_black
            ),
            "known_single_player_diagnostic_triangle_eliminated": eliminated,
            "known_triangle_expected_vertices_pixels": [
                [point[0], point[1]] for point in triangle
            ],
            "known_triangle_inside_pixels": inside_pixels,
            "known_triangle_inside_present_black_pixels": inside_present_black,
            "known_triangle_outside_target_pixels": outside_pixels,
            "known_triangle_outside_present_nonblack_pixels": outside_present_nonblack,
            "known_triangle_absent_target_black_pixels": absent_target_black,
            "ordinary_single_player_owner_world_visible": False,
            "passed": visible or rasterized_black or eliminated,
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
