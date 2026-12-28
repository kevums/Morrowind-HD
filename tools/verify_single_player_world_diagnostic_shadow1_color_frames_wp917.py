#!/usr/bin/env python3
"""Classify the WP-917 WorldLit shadowCoord1-output COLOR0 framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_shadow0_color_frames_wp916 import (
        verify as verify_wp916,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_shadow0_color_frames_wp916 import (
        verify as verify_wp916,
    )


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp916(present_path, absent_path)
    inherited = str(result["classification"])
    visible = inherited == "visible_with_worldlit_shadow0_vertex_color"
    black = inherited == "worldlit_shadow0_vertex_color_rasterized_black"
    eliminated = inherited == "worldlit_shadow0_vertex_color_eliminated"
    classification = (
        "visible_with_worldlit_shadow1_vertex_color"
        if visible
        else "worldlit_shadow1_vertex_color_rasterized_black"
        if black
        else "worldlit_shadow1_vertex_color_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-917",
            "inherited_wp916_classification": inherited,
            "classification": classification,
            "visible_with_worldlit_shadow0_vertex_color": False,
            "visible_with_worldlit_shadow1_vertex_color": visible,
            "worldlit_shadow1_vertex_color_rasterized_black": black,
            "worldlit_shadow1_vertex_color_eliminated": eliminated,
            "ordinary_single_player_owner_world_visible": False,
            "physical_ps3_evidence": False,
            "passed": visible or black,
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
