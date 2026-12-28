#!/usr/bin/env python3
"""Compare WP-916 shadow0, WP-917 shadow1, and WP-913 full output frames."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from compare_input_view_signature_color_frames_wp915 import compare as compare_wp915
except ModuleNotFoundError:
    from tools.compare_input_view_signature_color_frames_wp915 import compare as compare_wp915


def compare(
    shadow0_path: Path, shadow1_path: Path, signature_path: Path
) -> dict[str, object]:
    inherited = compare_wp915(shadow0_path, shadow1_path, signature_path)
    inherited_classification = str(inherited["classification"])
    no_effect = inherited_classification == "view_position_output_no_side_effect"
    complete = inherited_classification == (
        "view_position_output_reproduces_complete_signature_side_effect"
    )
    partial = inherited_classification == (
        "view_position_output_reproduces_partial_signature_side_effect"
    )
    distinct = inherited_classification == (
        "view_position_output_has_distinct_outside_target_effect"
    )
    classification = (
        "shadow1_output_no_side_effect"
        if no_effect
        else "shadow1_output_reproduces_complete_signature_side_effect"
        if complete
        else "shadow1_output_reproduces_partial_signature_side_effect"
        if partial
        else "shadow1_output_has_distinct_outside_target_effect"
        if distinct
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-917",
        "classification": classification,
        "inherited_wp915_classification": inherited_classification,
        "dimensions_match": inherited["dimensions_match"],
        "width": inherited["width"],
        "height": inherited["height"],
        "diagnostic_target_box": inherited["diagnostic_target_box"],
        "shadow0_vs_shadow1_differing_pixels": inherited[
            "minimal_vs_view_position_differing_pixels"
        ],
        "shadow0_vs_shadow1_target_differing_pixels": inherited[
            "minimal_vs_view_position_target_differing_pixels"
        ],
        "shadow0_vs_shadow1_outside_target_differing_pixels": inherited[
            "minimal_vs_view_position_outside_target_differing_pixels"
        ],
        "shadow0_vs_shadow1_differing_bounding_box": inherited[
            "minimal_vs_view_position_differing_bounding_box"
        ],
        "shadow0_target_magenta_pixels": inherited[
            "minimal_target_magenta_pixels"
        ],
        "shadow1_target_magenta_pixels": inherited[
            "view_position_target_magenta_pixels"
        ],
        "shadow0_vs_signature_differing_pixels": inherited[
            "minimal_vs_signature_differing_pixels"
        ],
        "shadow1_difference_matching_signature_pixels": inherited[
            "view_position_difference_matching_signature_pixels"
        ],
        "shadow1_output_no_side_effect": no_effect,
        "shadow1_output_reproduces_complete_signature_side_effect": complete,
        "shadow1_output_reproduces_partial_signature_side_effect": partial,
        "shadow1_output_has_distinct_outside_target_effect": distinct,
        "worldlit_input_layout_and_binding_retained": inherited[
            "worldlit_input_layout_and_binding_retained"
        ],
        "shadow0_present_sha256": inherited["minimal_present_sha256"],
        "shadow1_present_sha256": inherited["view_position_present_sha256"],
        "signature_present_sha256": inherited["signature_present_sha256"],
        "ordinary_single_player_owner_world_visible": False,
        "production_worldlit_lighting_cleared": False,
        "physical_ps3_evidence": False,
        "passed": inherited["passed"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shadow0", type=Path, required=True)
    parser.add_argument("--shadow1", type=Path, required=True)
    parser.add_argument("--signature", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.shadow0, args.shadow1, args.signature)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
