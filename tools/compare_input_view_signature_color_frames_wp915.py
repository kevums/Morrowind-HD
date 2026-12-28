#!/usr/bin/env python3
"""Compare WP-914 minimal, WP-915 TEXCOORD1, and WP-913 full outputs."""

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
    minimal_path: Path, view_position_path: Path, signature_path: Path
) -> dict[str, object]:
    width, height, minimal = read_ppm(minimal_path)
    view_width, view_height, view_position = read_ppm(view_position_path)
    signature_width, signature_height, signature = read_ppm(signature_path)
    dimensions_match = (
        (width, height) == (view_width, view_height)
        and (width, height) == (signature_width, signature_height)
    )
    left = int(width * 0.35)
    right = width - left
    top = int(height * 0.35)
    bottom = height - top
    if dimensions_match:
        view_difference = {
            index
            for index in range(width * height)
            if minimal[index * 3 : index * 3 + 3]
            != view_position[index * 3 : index * 3 + 3]
        }
        signature_difference = {
            index
            for index in range(width * height)
            if minimal[index * 3 : index * 3 + 3]
            != signature[index * 3 : index * 3 + 3]
        }
    else:
        view_difference = set()
        signature_difference = set()
    target_view_difference = {
        index
        for index in view_difference
        if left <= index % width < right and top <= index // width < bottom
    }
    matching_signature_pixels = {
        index
        for index in view_difference & signature_difference
        if view_position[index * 3 : index * 3 + 3]
        == signature[index * 3 : index * 3 + 3]
    }
    view_target_magenta = 0
    minimal_target_magenta = 0
    for y in range(top, bottom):
        for x in range(left, right):
            offset = (y * width + x) * 3
            before = minimal[offset : offset + 3]
            after = view_position[offset : offset + 3]
            minimal_target_magenta += (
                before[0] >= 192 and before[1] <= 64 and before[2] >= 192
            )
            view_target_magenta += (
                after[0] >= 192 and after[1] <= 64 and after[2] >= 192
            )
    target_match = (
        dimensions_match
        and not target_view_difference
        and minimal_target_magenta > 0
        and view_target_magenta == minimal_target_magenta
    )
    complete_frame_match = dimensions_match and not view_difference
    reproduces_complete_side_effect = (
        target_match
        and bool(view_difference)
        and view_difference == signature_difference
        and matching_signature_pixels == view_difference
    )
    reproduces_partial_side_effect = (
        target_match
        and bool(view_difference)
        and matching_signature_pixels == view_difference
        and view_difference < signature_difference
    )
    if complete_frame_match:
        classification = "view_position_output_no_side_effect"
    elif reproduces_complete_side_effect:
        classification = "view_position_output_reproduces_complete_signature_side_effect"
    elif reproduces_partial_side_effect:
        classification = "view_position_output_reproduces_partial_signature_side_effect"
    elif target_match:
        classification = "view_position_output_has_distinct_outside_target_effect"
    else:
        classification = "inconclusive"
    bounding_box = None
    if view_difference:
        xs = [index % width for index in view_difference]
        ys = [index // width for index in view_difference]
        bounding_box = {
            "x": min(xs),
            "y": min(ys),
            "width": max(xs) - min(xs) + 1,
            "height": max(ys) - min(ys) + 1,
        }
    return {
        "schema_version": 1,
        "work_package": "WP-915",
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
        "minimal_vs_view_position_differing_pixels": len(view_difference),
        "minimal_vs_view_position_target_differing_pixels": len(
            target_view_difference
        ),
        "minimal_vs_view_position_outside_target_differing_pixels": (
            len(view_difference) - len(target_view_difference)
        ),
        "minimal_vs_view_position_differing_bounding_box": bounding_box,
        "minimal_target_magenta_pixels": minimal_target_magenta,
        "view_position_target_magenta_pixels": view_target_magenta,
        "minimal_vs_signature_differing_pixels": len(signature_difference),
        "view_position_difference_matching_signature_pixels": len(
            matching_signature_pixels
        ),
        "view_position_output_no_side_effect": complete_frame_match,
        "view_position_output_reproduces_complete_signature_side_effect": (
            reproduces_complete_side_effect
        ),
        "view_position_output_reproduces_partial_signature_side_effect": (
            reproduces_partial_side_effect
        ),
        "worldlit_input_layout_and_binding_retained": target_match,
        "minimal_present_sha256": sha256(minimal_path),
        "view_position_present_sha256": sha256(view_position_path),
        "signature_present_sha256": sha256(signature_path),
        "ordinary_single_player_owner_world_visible": False,
        "production_worldlit_lighting_cleared": False,
        "physical_ps3_evidence": False,
        "passed": target_match,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minimal", type=Path, required=True)
    parser.add_argument("--view-position", type=Path, required=True)
    parser.add_argument("--signature", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.minimal, args.view_position, args.signature)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
