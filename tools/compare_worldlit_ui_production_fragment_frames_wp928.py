#!/usr/bin/env python3
"""Compare WP-928 production-fragment output with UI and dynamic controls."""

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


def compare(
    ui_reference_path: Path,
    dynamic_production_path: Path,
    branch_free_production_path: Path,
) -> dict[str, object]:
    width, height, ui_reference = read_ppm(ui_reference_path)
    dynamic_width, dynamic_height, dynamic = read_ppm(dynamic_production_path)
    production_width, production_height, production = read_ppm(
        branch_free_production_path
    )
    dimensions_match = (
        (width, height) == (dynamic_width, dynamic_height)
        and (width, height) == (production_width, production_height)
    )
    triangle_points = (
        ((-0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.0 + 1.0) * width * 0.5, (1.0 - 0.28) * height * 0.5),
    )
    triangle = {
        y * width + x
        for y in range(height)
        for x in range(width)
        if _inside_triangle(x + 0.5, y + 0.5, *triangle_points)
    }
    if dimensions_match:
        ui_difference = {
            index
            for index in range(width * height)
            if ui_reference[index * 3 : index * 3 + 3]
            != production[index * 3 : index * 3 + 3]
        }
        dynamic_difference = {
            index
            for index in range(width * height)
            if dynamic[index * 3 : index * 3 + 3]
            != production[index * 3 : index * 3 + 3]
        }
    else:
        ui_difference = set()
        dynamic_difference = set()
    production_magenta = 0
    dynamic_black = 0
    for index in triangle:
        offset = index * 3
        after = production[offset : offset + 3]
        before = dynamic[offset : offset + 3]
        production_magenta += (
            after[0] >= 192 and after[1] <= 64 and after[2] >= 192
        )
        dynamic_black += max(before) <= 16
    ui_outside_difference = ui_difference - triangle
    dynamic_outside_difference = dynamic_difference - triangle
    dynamic_replaced = (
        dimensions_match
        and dynamic_difference == triangle
        and production_magenta > 0
        and dynamic_black > 0
    )
    ui_equivalent = dimensions_match and not ui_difference
    ui_difference_bounded = dimensions_match and not ui_outside_difference
    passed = dynamic_replaced and ui_difference_bounded
    classification = (
        "production_fragment_matches_ui_reference_and_replaces_dynamic_black"
        if passed and ui_equivalent
        else "production_fragment_visible_and_replaces_dynamic_black"
        if passed
        else "production_fragment_has_outside_triangle_change"
        if dimensions_match
        and (ui_outside_difference or dynamic_outside_difference)
        else "production_fragment_does_not_replace_dynamic_black"
        if dimensions_match
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-928",
        "classification": classification,
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "known_triangle_pixels": len(triangle),
        "ui_reference_vs_production_differing_pixels": len(ui_difference),
        "ui_reference_vs_production_outside_differing_pixels": len(
            ui_outside_difference
        ),
        "dynamic_production_vs_branch_free_production_differing_pixels": len(
            dynamic_difference
        ),
        "dynamic_production_vs_branch_free_production_outside_differing_pixels": len(
            dynamic_outside_difference
        ),
        "branch_free_production_triangle_magenta_pixels": production_magenta,
        "dynamic_production_triangle_black_pixels": dynamic_black,
        "production_fragment_matches_ui_reference": ui_equivalent,
        "production_fragment_difference_bounded_to_triangle": (
            ui_difference_bounded
        ),
        "branch_free_production_replaces_dynamic_black": dynamic_replaced,
        "ui_reference_present_sha256": sha256(ui_reference_path),
        "dynamic_production_present_sha256": sha256(dynamic_production_path),
        "branch_free_production_present_sha256": sha256(
            branch_free_production_path
        ),
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": passed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ui-reference", type=Path, required=True)
    parser.add_argument("--dynamic-production", type=Path, required=True)
    parser.add_argument("--branch-free-production", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(
        args.ui_reference,
        args.dynamic_production,
        args.branch_free_production,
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
