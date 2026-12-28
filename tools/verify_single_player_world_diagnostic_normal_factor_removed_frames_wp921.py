#!/usr/bin/env python3
"""Classify the WP-921 exact WP-913 shader-source framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_view_shadows_color_frames_wp920 import (
        verify as inherited_verify,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_view_shadows_color_frames_wp920 import (
        verify as inherited_verify,
    )


def verify(present: Path, absent: Path) -> dict[str, object]:
    result = inherited_verify(present, absent)
    inherited = str(result["classification"])
    visible = inherited == "visible_with_worldlit_view_shadows_vertex_color"
    black = inherited == "worldlit_view_shadows_vertex_color_rasterized_black"
    eliminated = inherited == "worldlit_view_shadows_vertex_color_eliminated"
    classification = (
        "visible_with_worldlit_normal_factor_removed_vertex_color"
        if visible
        else "worldlit_normal_factor_removed_vertex_color_rasterized_black"
        if black
        else "worldlit_normal_factor_removed_vertex_color_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-921",
            "inherited_wp920_classification": inherited,
            "classification": classification,
            "visible_with_worldlit_view_shadows_vertex_color": False,
            "visible_with_worldlit_normal_factor_removed_vertex_color": visible,
            "worldlit_normal_factor_removed_vertex_color_rasterized_black": black,
            "worldlit_normal_factor_removed_vertex_color_eliminated": eliminated,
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
