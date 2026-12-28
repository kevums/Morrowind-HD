#!/usr/bin/env python3
"""Require visible output through the WP-928 production WorldLit fragment."""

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
        "visible_with_worldlit_production_fragment"
        if visible
        else "worldlit_production_fragment_rasterized_black"
        if black
        else "worldlit_production_fragment_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-928",
            "inherited_wp907_classification": inherited,
            "classification": classification,
            "runtime_worldlit_vertex_program": "world_lit_branch_free_primary",
            "runtime_worldlit_fragment_program": "world_lit",
            "visible_with_known_single_player_diagnostic_triangle": False,
            "visible_with_worldlit_production_fragment": visible,
            "worldlit_production_fragment_rasterized_black": black,
            "worldlit_production_fragment_eliminated": eliminated,
            "ordinary_single_player_owner_world_visible": False,
            "physical_ps3_evidence": False,
            "passed": visible,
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
