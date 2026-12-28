#!/usr/bin/env python3
"""Classify the WP-910 WorldLit COLOR0 lighting framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_world_vertex_frames_wp909 import (
        verify as verify_wp909,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_world_vertex_frames_wp909 import (
        verify as verify_wp909,
    )


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp909(present_path, absent_path)
    inherited = str(result["classification"])
    visible = inherited == "visible_with_worldlit_vertex_constant_fragment"
    black = inherited == "worldlit_vertex_constant_fragment_rasterized_black"
    eliminated = inherited == "worldlit_vertex_constant_fragment_eliminated"
    classification = (
        "visible_with_worldlit_vertex_lighting_varying"
        if visible
        else "worldlit_vertex_lighting_varying_rasterized_black"
        if black
        else "worldlit_vertex_lighting_varying_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-910",
            "inherited_wp909_classification": inherited,
            "classification": classification,
            "visible_with_worldlit_vertex_constant_fragment": False,
            "visible_with_worldlit_vertex_lighting_varying": visible,
            "worldlit_vertex_lighting_varying_rasterized_black": black,
            "worldlit_vertex_lighting_varying_eliminated": eliminated,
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
