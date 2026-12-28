#!/usr/bin/env python3
"""Compare WP925, WP926, and WP910 frames around point-light primary RGB."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

try:
    from verify_remote_actor_ab_frames_wp898 import read_ppm
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import read_ppm


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(
    directional_diffuse_path: Path,
    point_light_primary_path: Path,
    production_lighting_path: Path,
) -> dict[str, object]:
    width, height, directional = read_ppm(directional_diffuse_path)
    point_width, point_height, point = read_ppm(point_light_primary_path)
    production_width, production_height, production = read_ppm(
        production_lighting_path
    )
    dimensions_match = (
        (width, height) == (point_width, point_height)
        and (width, height) == (production_width, production_height)
    )
    left = int(width * 0.35)
    right = width - left
    top = int(height * 0.35)
    bottom = height - top
    if dimensions_match:
        directional_difference = {
            index
            for index in range(width * height)
            if directional[index * 3 : index * 3 + 3]
            != point[index * 3 : index * 3 + 3]
        }
        production_difference = {
            index
            for index in range(width * height)
            if point[index * 3 : index * 3 + 3]
            != production[index * 3 : index * 3 + 3]
        }
    else:
        directional_difference = set()
        production_difference = set()
    production_target_difference = {
        index
        for index in production_difference
        if left <= index % width < right and top <= index // width < bottom
    }
    directional_target_difference = {
        index
        for index in directional_difference
        if left <= index % width < right and top <= index // width < bottom
    }
    directional_outside_difference = (
        directional_difference - directional_target_difference
    )
    production_outside_difference = (
        production_difference - production_target_difference
    )
    directional_target_white = 0
    point_target_white = 0
    matching_white = 0
    point_expected_channels = 0
    directional_reference: set[int] = set()
    point_red_values: list[int] = []
    point_green_values: list[int] = []
    point_blue_values: list[int] = []
    for y in range(top, bottom):
        for x in range(left, right):
            offset = (y * width + x) * 3
            before = directional[offset : offset + 3]
            after = point[offset : offset + 3]
            before_white = min(before) >= 192
            after_white = min(after) >= 192
            directional_target_white += before_white
            point_target_white += after_white
            matching_white += before_white and after_white
            if before_white:
                directional_reference.add(y * width + x)
                point_red_values.append(after[0])
                point_green_values.append(after[1])
                point_blue_values.append(after[2])
                point_expected_channels += (
                    192 <= after[0] < 255
                    and after[1] >= 250
                    and after[2] >= 250
                )
    reaches_distance_shaded_white = (
        dimensions_match
        and bool(directional_reference)
        and point_expected_channels * 100 >= len(directional_reference) * 95
        and directional_difference == directional_reference
        and production_difference == directional_reference
        and not directional_outside_difference
        and not production_outside_difference
    )
    differs_from_black_production_at_target = (
        dimensions_match
        and bool(production_target_difference)
        and not production_outside_difference
    )
    classification = (
        "point_light_primary_reaches_distance_shaded_expected_white"
        if reaches_distance_shaded_white
        else "point_light_primary_has_outside_target_effect"
        if production_outside_difference or directional_outside_difference
        else "point_light_primary_changes_channels_unexpectedly"
        if dimensions_match and bool(directional_reference)
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-926",
        "classification": classification,
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "diagnostic_target_box": {
            "x": left,
            "y": top,
            "width": right - left,
            "height": bottom - top,
        },
        "directional_diffuse_vs_point_light_primary_differing_pixels": len(
            directional_difference
        ),
        "directional_diffuse_vs_point_light_primary_target_differing_pixels": len(
            directional_target_difference
        ),
        "directional_diffuse_vs_point_light_primary_outside_differing_pixels": len(
            directional_outside_difference
        ),
        "point_light_primary_vs_production_lighting_differing_pixels": len(
            production_difference
        ),
        "point_light_primary_vs_production_target_differing_pixels": len(
            production_target_difference
        ),
        "point_light_primary_vs_production_outside_differing_pixels": len(
            production_outside_difference
        ),
        "directional_diffuse_target_white_pixels": directional_target_white,
        "point_light_primary_target_white_pixels": point_target_white,
        "directional_point_matching_white_pixels": matching_white,
        "point_light_primary_expected_channel_pixels": point_expected_channels,
        "point_light_primary_red_min": min(point_red_values, default=0),
        "point_light_primary_red_max": max(point_red_values, default=0),
        "point_light_primary_green_min": min(point_green_values, default=0),
        "point_light_primary_green_max": max(point_green_values, default=0),
        "point_light_primary_blue_min": min(point_blue_values, default=0),
        "point_light_primary_blue_max": max(point_blue_values, default=0),
        "point_light_primary_reaches_distance_shaded_expected_white": (
            reaches_distance_shaded_white
        ),
        "point_light_primary_differs_from_black_production_at_target": (
            differs_from_black_production_at_target
        ),
        "directional_diffuse_present_sha256": sha256(directional_diffuse_path),
        "point_light_primary_present_sha256": sha256(point_light_primary_path),
        "production_lighting_present_sha256": sha256(production_lighting_path),
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": reaches_distance_shaded_white,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directional-diffuse", type=Path, required=True)
    parser.add_argument("--point-light-primary", type=Path, required=True)
    parser.add_argument("--production-lighting", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(
        args.directional_diffuse,
        args.point_light_primary,
        args.production_lighting,
    )
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
