#!/usr/bin/env python3
"""Classify the WP-905 full diagnostic-raster single-player framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_diagnostic_frames_wp904 import verify as verify_wp904
except ModuleNotFoundError:
    from tools.verify_single_player_world_diagnostic_frames_wp904 import (
        verify as verify_wp904,
    )


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp904(present_path, absent_path)
    inherited = str(result["classification"])
    visible = inherited == "visible_with_diagnostic_single_player_material"
    eliminated = inherited == "diagnostic_single_player_material_eliminated"
    classification = (
        "visible_with_diagnostic_single_player_material_and_raster"
        if visible
        else "diagnostic_single_player_material_and_raster_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-905",
            "inherited_wp904_classification": inherited,
            "classification": classification,
            "visible_with_diagnostic_single_player_material": False,
            "visible_with_diagnostic_single_player_material_and_raster": visible,
            "diagnostic_single_player_material_and_raster_eliminated": eliminated,
            "ordinary_single_player_owner_world_visible": False,
            "passed": visible or eliminated,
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
