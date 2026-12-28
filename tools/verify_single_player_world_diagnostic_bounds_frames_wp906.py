#!/usr/bin/env python3
"""Classify the WP-906 bounds-transformed single-player framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_raster_frames_wp905 import (
        verify as verify_wp905,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_raster_frames_wp905 import (
        verify as verify_wp905,
    )

try:
    from verify_remote_actor_ab_frames_wp898 import read_ppm
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import read_ppm


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp905(present_path, absent_path)
    inherited = str(result["classification"])
    if not result.get("dimensions_match"):
        result.update(
            {
                "work_package": "WP-906",
                "inherited_wp905_classification": inherited,
                "classification": "inconclusive",
                "visible_with_diagnostic_single_player_bounds_transform": False,
                "diagnostic_single_player_bounds_transform_eliminated": False,
                "ordinary_single_player_owner_world_visible": False,
                "passed": False,
            }
        )
        return result

    width, height, present = read_ppm(present_path)
    _, _, absent = read_ppm(absent_path)
    # applySinglePlayerWorldDiagnosticBounds maps every finite source bound to
    # clip coordinates [-0.32, +0.32].  Keep a one-percent inset from the
    # rasterized boundary and classify the central 30% target independently.
    left = int(width * 0.35)
    right = width - left
    top = int(height * 0.35)
    bottom = height - top
    target_differing = 0
    present_magenta = 0
    absent_magenta = 0
    for y in range(top, bottom):
        for x in range(left, right):
            offset = (y * width + x) * 3
            before = present[offset : offset + 3]
            after = absent[offset : offset + 3]
            target_differing += before != after
            present_magenta += (
                before[0] >= 192 and before[1] <= 64 and before[2] >= 192
            )
            absent_magenta += (
                after[0] >= 192 and after[1] <= 64 and after[2] >= 192
            )
    magenta_gain = present_magenta - absent_magenta
    visible = target_differing >= 8 and magenta_gain >= 8
    eliminated = target_differing == 0 and magenta_gain == 0
    outside_differing = int(result["differing_pixels"]) - target_differing
    classification = (
        "visible_with_diagnostic_single_player_bounds_transform"
        if visible
        else "diagnostic_single_player_bounds_transform_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-906",
            "inherited_wp905_classification": inherited,
            "classification": classification,
            "visible_with_diagnostic_single_player_material_and_raster": False,
            "visible_with_diagnostic_single_player_bounds_transform": visible,
            "diagnostic_single_player_bounds_transform_eliminated": eliminated,
            "diagnostic_target_box": {
                "x": left,
                "y": top,
                "width": right - left,
                "height": bottom - top,
            },
            "diagnostic_target_differing_pixels": target_differing,
            "diagnostic_target_present_magenta_pixels": present_magenta,
            "diagnostic_target_absent_magenta_pixels": absent_magenta,
            "diagnostic_target_magenta_gain": magenta_gain,
            "outside_diagnostic_target_differing_pixels": outside_differing,
            "world_pass_lifecycle_difference_observed": (
                eliminated and outside_differing > 0
            ),
            "ordinary_single_player_owner_world_visible": False,
            "passed": visible or eliminated,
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
