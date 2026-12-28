#!/usr/bin/env python3
"""Compare WP-912, WP-913, and WP-914 diagnostic present frames."""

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


def _pair_metrics(
    width: int,
    height: int,
    baseline: bytes,
    candidate: bytes,
) -> dict[str, object]:
    differing_indices = [
        index
        for index in range(width * height)
        if baseline[index * 3 : index * 3 + 3]
        != candidate[index * 3 : index * 3 + 3]
    ]
    left = int(width * 0.35)
    right = width - left
    top = int(height * 0.35)
    bottom = height - top
    target_differing = sum(
        left <= index % width < right and top <= index // width < bottom
        for index in differing_indices
    )
    baseline_target_magenta = 0
    candidate_target_magenta = 0
    for y in range(top, bottom):
        for x in range(left, right):
            offset = (y * width + x) * 3
            before = baseline[offset : offset + 3]
            after = candidate[offset : offset + 3]
            baseline_target_magenta += (
                before[0] >= 192 and before[1] <= 64 and before[2] >= 192
            )
            candidate_target_magenta += (
                after[0] >= 192 and after[1] <= 64 and after[2] >= 192
            )
    bounding_box = None
    if differing_indices:
        xs = [index % width for index in differing_indices]
        ys = [index // width for index in differing_indices]
        bounding_box = {
            "x": min(xs),
            "y": min(ys),
            "width": max(xs) - min(xs) + 1,
            "height": max(ys) - min(ys) + 1,
        }
    return {
        "differing_pixels": len(differing_indices),
        "differing_bounding_box": bounding_box,
        "diagnostic_target_differing_pixels": target_differing,
        "outside_diagnostic_target_differing_pixels": (
            len(differing_indices) - target_differing
        ),
        "all_differences_outside_diagnostic_target": (
            bool(differing_indices) and target_differing == 0
        ),
        "baseline_target_magenta_pixels": baseline_target_magenta,
        "candidate_target_magenta_pixels": candidate_target_magenta,
        "target_match": (
            target_differing == 0
            and baseline_target_magenta > 0
            and candidate_target_magenta == baseline_target_magenta
        ),
        "complete_frame_match": not differing_indices,
    }


def compare(
    vertex_color_path: Path,
    signature_color_path: Path,
    input_color_path: Path,
) -> dict[str, object]:
    width, height, vertex_color = read_ppm(vertex_color_path)
    signature_width, signature_height, signature_color = read_ppm(
        signature_color_path
    )
    input_width, input_height, input_color = read_ppm(input_color_path)
    dimensions_match = (
        (width, height) == (signature_width, signature_height)
        and (width, height) == (input_width, input_height)
    )
    if dimensions_match:
        wp912_vs_wp914 = _pair_metrics(width, height, vertex_color, input_color)
        wp913_vs_wp914 = _pair_metrics(width, height, signature_color, input_color)
    else:
        empty = {
            "differing_pixels": 0,
            "differing_bounding_box": None,
            "diagnostic_target_differing_pixels": 0,
            "outside_diagnostic_target_differing_pixels": 0,
            "all_differences_outside_diagnostic_target": False,
            "baseline_target_magenta_pixels": 0,
            "candidate_target_magenta_pixels": 0,
            "target_match": False,
            "complete_frame_match": False,
        }
        wp912_vs_wp914 = dict(empty)
        wp913_vs_wp914 = dict(empty)
    exact_wp912_match = dimensions_match and bool(
        wp912_vs_wp914["complete_frame_match"]
    )
    signature_side_effect_removed = (
        exact_wp912_match
        and bool(wp913_vs_wp914["target_match"])
        and bool(wp913_vs_wp914["all_differences_outside_diagnostic_target"])
    )
    input_layout_retained = dimensions_match and bool(
        wp912_vs_wp914["target_match"]
    )
    classification = (
        "minimal_output_removes_signature_side_effect"
        if signature_side_effect_removed
        else "minimal_output_matches_compact_vertex_color"
        if exact_wp912_match
        else "worldlit_input_retained_minimal_output_side_effect_open"
        if input_layout_retained
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-914",
        "classification": classification,
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "diagnostic_target_box": {
            "x": int(width * 0.35),
            "y": int(height * 0.35),
            "width": width - 2 * int(width * 0.35),
            "height": height - 2 * int(height * 0.35),
        },
        "wp912_vs_wp914": wp912_vs_wp914,
        "wp913_vs_wp914": wp913_vs_wp914,
        "wp912_present_sha256": sha256(vertex_color_path),
        "wp913_present_sha256": sha256(signature_color_path),
        "wp914_present_sha256": sha256(input_color_path),
        "worldlit_input_layout_and_binding_retained": input_layout_retained,
        "minimal_output_matches_compact_vertex_color": exact_wp912_match,
        "complete_worldlit_output_signature_side_effect_removed": (
            signature_side_effect_removed
        ),
        "production_worldlit_lighting_cleared": False,
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": input_layout_retained,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vertex-color", type=Path, required=True)
    parser.add_argument("--signature-color", type=Path, required=True)
    parser.add_argument("--input-color", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.vertex_color, args.signature_color, args.input_color)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
