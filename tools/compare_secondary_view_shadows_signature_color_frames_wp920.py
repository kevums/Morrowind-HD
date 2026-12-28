#!/usr/bin/env python3
"""Compare WP919, WP920, and WP913 frames to isolate view-space shadows."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from compare_input_view_signature_color_frames_wp915 import (
        compare as inherited_compare,
    )
except ModuleNotFoundError:
    from tools.compare_input_view_signature_color_frames_wp915 import (
        compare as inherited_compare,
    )


def compare(
    secondary: Path, view_shadows: Path, signature: Path
) -> dict[str, object]:
    inherited = inherited_compare(secondary, view_shadows, signature)
    inherited_classification = str(inherited["classification"])
    no_side_effect = inherited_classification == "view_position_output_no_side_effect"
    complete = (
        inherited_classification
        == "view_position_output_reproduces_complete_signature_side_effect"
    )
    partial = (
        inherited_classification
        == "view_position_output_reproduces_partial_signature_side_effect"
    )
    distinct = (
        inherited_classification
        == "view_position_output_has_distinct_outside_target_effect"
    )
    classification = (
        "view_space_shadows_reproduce_complete_signature_side_effect"
        if complete
        else "view_space_shadows_reproduce_partial_signature_side_effect"
        if partial
        else "view_space_shadows_no_side_effect"
        if no_side_effect
        else "view_space_shadows_have_distinct_outside_target_effect"
        if distinct
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-920",
        "classification": classification,
        "dimensions_match": inherited["dimensions_match"],
        "width": inherited["width"],
        "height": inherited["height"],
        "diagnostic_target_box": inherited["diagnostic_target_box"],
        "secondary_vs_view_shadows_differing_pixels": inherited[
            "minimal_vs_view_position_differing_pixels"
        ],
        "secondary_vs_view_shadows_target_differing_pixels": inherited[
            "minimal_vs_view_position_target_differing_pixels"
        ],
        "secondary_vs_view_shadows_outside_target_differing_pixels": inherited[
            "minimal_vs_view_position_outside_target_differing_pixels"
        ],
        "secondary_vs_view_shadows_differing_bounding_box": inherited[
            "minimal_vs_view_position_differing_bounding_box"
        ],
        "secondary_vs_signature_differing_pixels": inherited[
            "minimal_vs_signature_differing_pixels"
        ],
        "view_shadows_difference_matching_signature_pixels": inherited[
            "view_position_difference_matching_signature_pixels"
        ],
        "view_space_shadows_no_side_effect": no_side_effect,
        "view_space_shadows_reproduce_complete_signature_side_effect": complete,
        "view_space_shadows_reproduce_partial_signature_side_effect": partial,
        "view_space_shadows_have_distinct_outside_target_effect": distinct,
        "secondary_present_sha256": inherited["minimal_present_sha256"],
        "view_shadows_present_sha256": inherited["view_position_present_sha256"],
        "signature_present_sha256": inherited["signature_present_sha256"],
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": inherited["passed"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--secondary", type=Path, required=True)
    parser.add_argument("--view-shadows", type=Path, required=True)
    parser.add_argument("--signature", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.secondary, args.view_shadows, args.signature)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
