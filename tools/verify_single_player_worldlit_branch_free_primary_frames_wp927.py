#!/usr/bin/env python3
"""Require visible WP-927 output from the production WorldLit primary override."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_lighting_frames_wp910 import (
        verify as verify_wp910,
    )
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_lighting_frames_wp910 import (
        verify as verify_wp910,
    )


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp910(present_path, absent_path)
    inherited = str(result["classification"])
    visible = inherited == "visible_with_worldlit_vertex_lighting_varying"
    black = inherited == "worldlit_vertex_lighting_varying_rasterized_black"
    eliminated = inherited == "worldlit_vertex_lighting_varying_eliminated"
    classification = (
        "visible_with_worldlit_branch_free_primary"
        if visible
        else "worldlit_branch_free_primary_rasterized_black"
        if black
        else "worldlit_branch_free_primary_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-927",
            "inherited_wp910_classification": inherited,
            "classification": classification,
            "runtime_worldlit_vertex_program": "world_lit_branch_free_primary",
            "visible_with_worldlit_vertex_lighting_varying": False,
            "visible_with_worldlit_branch_free_primary": visible,
            "worldlit_branch_free_primary_rasterized_black": black,
            "worldlit_branch_free_primary_eliminated": eliminated,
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
