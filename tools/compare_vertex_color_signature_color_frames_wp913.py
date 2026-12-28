#!/usr/bin/env python3
"""Compare WP-912 compact vertex COLOR0 with WP-913 WorldLit-signature output."""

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


def compare(vertex_color_path: Path, signature_color_path: Path) -> dict[str, object]:
    width, height, vertex_color = read_ppm(vertex_color_path)
    other_width, other_height, signature_color = read_ppm(signature_color_path)
    dimensions_match = (width, height) == (other_width, other_height)
    pixel_count = min(width * height, other_width * other_height)
    differing_indices = [
        index
        for index in range(pixel_count)
        if vertex_color[index * 3 : index * 3 + 3]
        != signature_color[index * 3 : index * 3 + 3]
    ]
    differing = len(differing_indices)
    left = int(width * 0.35)
    right = width - left
    top = int(height * 0.35)
    bottom = height - top
    target_differing = sum(
        left <= index % width < right and top <= index // width < bottom
        for index in differing_indices
    )
    outside_target_differing = differing - target_differing
    vertex_target_magenta = 0
    signature_target_magenta = 0
    for y in range(top, bottom):
        for x in range(left, right):
            offset = (y * width + x) * 3
            before = vertex_color[offset : offset + 3]
            after = signature_color[offset : offset + 3]
            vertex_target_magenta += (
                before[0] >= 192 and before[1] <= 64 and before[2] >= 192
            )
            signature_target_magenta += (
                after[0] >= 192 and after[1] <= 64 and after[2] >= 192
            )
    vertex_color_hash = sha256(vertex_color_path)
    signature_color_hash = sha256(signature_color_path)
    complete_frame_match = (
        dimensions_match
        and differing == 0
        and vertex_color_hash == signature_color_hash
    )
    input_layout_cleared = (
        dimensions_match
        and target_differing == 0
        and vertex_target_magenta > 0
        and signature_target_magenta == vertex_target_magenta
    )
    side_effect_open = input_layout_cleared and outside_target_differing > 0
    bounding_box = None
    if differing_indices:
        x_values = [index % width for index in differing_indices]
        y_values = [index // width for index in differing_indices]
        bounding_box = {
            "x": min(x_values),
            "y": min(y_values),
            "width": max(x_values) - min(x_values) + 1,
            "height": max(y_values) - min(y_values) + 1,
        }
    return {
        "schema_version": 1,
        "work_package": "WP-913",
        "classification": (
            "worldlit_signature_input_cleared_exact_frame_match"
            if complete_frame_match
            else "worldlit_signature_input_cleared_with_output_side_effect"
            if side_effect_open
            else "inconclusive"
        ),
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "differing_pixels": differing,
        "differing_bounding_box": bounding_box,
        "diagnostic_target_box": {
            "x": left,
            "y": top,
            "width": right - left,
            "height": bottom - top,
        },
        "diagnostic_target_differing_pixels": target_differing,
        "outside_diagnostic_target_differing_pixels": outside_target_differing,
        "all_differences_outside_diagnostic_target": (
            differing > 0 and target_differing == 0
        ),
        "vertex_color_target_magenta_pixels": vertex_target_magenta,
        "signature_color_target_magenta_pixels": signature_target_magenta,
        "vertex_color_present_sha256": vertex_color_hash,
        "signature_color_present_sha256": signature_color_hash,
        "ordinary_single_player_owner_world_visible": False,
        "complete_frame_match": complete_frame_match,
        "worldlit_input_layout_and_binding_cleared": input_layout_cleared,
        "signature_output_side_effect_open": side_effect_open,
        "production_worldlit_lighting_cleared": False,
        "physical_ps3_evidence": False,
        "passed": input_layout_cleared,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vertex-color", type=Path, required=True)
    parser.add_argument("--signature-color", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.vertex_color, args.signature_color)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
