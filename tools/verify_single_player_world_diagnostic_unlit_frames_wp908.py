#!/usr/bin/env python3
"""Classify the WP-908 unlit-magenta single-player framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_triangle_frames_wp907 import (
        verify as verify_wp907,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
        verify as verify_wp907,
    )


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp907(present_path, absent_path)
    inherited = str(result["classification"])
    visible = inherited == "visible_with_known_single_player_diagnostic_triangle"
    black = inherited == "known_single_player_diagnostic_triangle_rasterized_black"
    eliminated = inherited == "known_single_player_diagnostic_triangle_eliminated"
    classification = (
        "visible_with_unlit_single_player_diagnostic_triangle"
        if visible
        else "unlit_single_player_diagnostic_triangle_rasterized_black"
        if black
        else "unlit_single_player_diagnostic_triangle_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-908",
            "inherited_wp907_classification": inherited,
            "classification": classification,
            "visible_with_known_single_player_diagnostic_triangle": False,
            "visible_with_unlit_single_player_diagnostic_triangle": visible,
            "unlit_single_player_diagnostic_triangle_rasterized_black": black,
            "unlit_single_player_diagnostic_triangle_eliminated": eliminated,
            "ordinary_single_player_owner_world_visible": False,
            "passed": visible or black or eliminated,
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
