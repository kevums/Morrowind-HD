#!/usr/bin/env python3
"""Classify the WP-926 WorldLit point-light primary framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_directional_diffuse_frames_wp925 import (
        verify as verify_wp925,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_directional_diffuse_frames_wp925 import (
        verify as verify_wp925,
    )


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp925(present_path, absent_path)
    inherited = str(result["classification"])
    visible_white = bool(
        result["visible_with_worldlit_directional_diffuse_vertex_color"]
    )
    rasterized_black = bool(
        result["worldlit_directional_diffuse_vertex_color_rasterized_black"]
    )
    eliminated = bool(result["worldlit_directional_diffuse_vertex_color_eliminated"])
    classification = (
        "visible_with_worldlit_point_light_primary_vertex_color"
        if visible_white
        else "worldlit_point_light_primary_vertex_color_rasterized_black"
        if rasterized_black
        else "worldlit_point_light_primary_vertex_color_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-926",
            "inherited_wp925_classification": inherited,
            "classification": classification,
            "visible_with_worldlit_directional_diffuse_vertex_color": False,
            "worldlit_directional_diffuse_vertex_color_rasterized": False,
            "worldlit_directional_diffuse_vertex_color_rasterized_black": False,
            "worldlit_directional_diffuse_vertex_color_eliminated": False,
            "visible_with_worldlit_point_light_primary_vertex_color": visible_white,
            "worldlit_point_light_primary_vertex_color_rasterized": (
                visible_white or rasterized_black
            ),
            "worldlit_point_light_primary_vertex_color_rasterized_black": (
                rasterized_black
            ),
            "worldlit_point_light_primary_vertex_color_eliminated": eliminated,
            "point_light_primary_expected_color": [255, 255, 255],
            "point_light_primary_inside_pixels": result[
                "directional_diffuse_inside_pixels"
            ],
            "point_light_primary_inside_white_pixels": result[
                "directional_diffuse_inside_white_pixels"
            ],
            "point_light_primary_inside_changed_pixels": result[
                "directional_diffuse_inside_changed_pixels"
            ],
            "point_light_primary_inside_absent_black_pixels": result[
                "directional_diffuse_inside_absent_black_pixels"
            ],
            "ordinary_single_player_owner_world_visible": False,
            "physical_ps3_evidence": False,
            "passed": visible_white,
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
