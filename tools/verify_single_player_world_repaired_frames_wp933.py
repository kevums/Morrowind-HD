#!/usr/bin/env python3
"""Classify the controlled WP-933 repaired ordinary-world framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_single_player_world_frames_wp903 import verify as verify_wp903
except ModuleNotFoundError:
    from tools.verify_single_player_world_frames_wp903 import verify as verify_wp903


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp903(present_path, absent_path)
    if not result.get("dimensions_match"):
        result.update(
            {
                "work_package": "WP-933",
                "classification": "inconclusive",
                "scene_filling_world_difference_allowed": True,
                "ordinary_single_player_owner_world_visible": False,
                "passed": False,
            }
        )
        return result

    differing = int(result["differing_pixels"])
    world_differing = int(result["world_region_differing_pixels"])
    rgb_delta = int(result["rgb_absolute_delta"])
    owner_world_difference = (
        differing >= 64
        and world_differing >= 64
        and rgb_delta >= differing
    )
    eliminated = differing == 0
    classification = (
        "ordinary_single_player_owner_world_visible"
        if owner_world_difference
        else "ordinary_single_player_owner_world_eliminated"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-933",
            "classification": classification,
            "scene_filling_world_difference_allowed": True,
            "capture_controls_required_externally": True,
            "owner_world_difference": owner_world_difference,
            "ordinary_single_player_owner_world_visible": owner_world_difference,
            "ordinary_single_player_owner_world_eliminated": eliminated,
            "passed": owner_world_difference or eliminated,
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
