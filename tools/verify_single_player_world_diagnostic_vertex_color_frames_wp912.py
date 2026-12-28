#!/usr/bin/env python3
"""Classify the WP-912 vertex-COLOR0 input framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_color0_frames_wp911 import (
        verify as verify_wp911,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_color0_frames_wp911 import (
        verify as verify_wp911,
    )


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp911(present_path, absent_path)
    inherited = str(result["classification"])
    visible = inherited == "visible_with_constant_color0_world_position"
    black = inherited == "constant_color0_world_position_rasterized_black"
    eliminated = inherited == "constant_color0_world_position_eliminated"
    classification = (
        "visible_with_world_position_vertex_color"
        if visible
        else "world_position_vertex_color_rasterized_black"
        if black
        else "world_position_vertex_color_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-912",
            "inherited_wp911_classification": inherited,
            "classification": classification,
            "visible_with_constant_color0_world_position": False,
            "visible_with_world_position_vertex_color": visible,
            "world_position_vertex_color_rasterized_black": black,
            "world_position_vertex_color_eliminated": eliminated,
            "ordinary_single_player_owner_world_visible": False,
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
