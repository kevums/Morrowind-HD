#!/usr/bin/env python3
"""Classify the WP-903 ordinary single-player owner-world framebuffer A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_remote_actor_ab_frames_wp898 import verify as verify_wp898
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import verify as verify_wp898


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp898(present_path, absent_path)
    if not result.get("dimensions_match"):
        result.update(
            {
                "work_package": "WP-903",
                "classification": "inconclusive",
                "owner_world_difference": False,
                "passed": False,
            }
        )
        return result

    differing = int(result["differing_pixels"])
    total = int(result["total_pixels"])
    world_differing = int(result["world_region_differing_pixels"])
    owner_world_difference = (
        64 <= differing <= total * 3 // 4
        and world_differing >= 64
        and int(result["rgb_absolute_delta"]) >= differing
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
            "work_package": "WP-903",
            "classification": classification,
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
