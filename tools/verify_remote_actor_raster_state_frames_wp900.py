#!/usr/bin/env python3
"""Classify WP-900 actor pixels with edge-clipped localization support."""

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
                "work_package": "WP-900",
                "classification": "inconclusive",
                "edge_clipped_localized": False,
                "passed": False,
            }
        )
        return result

    differing = int(result["differing_pixels"])
    width = int(result["width"])
    height = int(result["height"])
    bbox = result["bounding_box"]
    touches_vertical_edge = (
        int(bbox["y"]) == 0
        or int(bbox["y"]) + int(bbox["height"]) == height
    )
    edge_clipped_localized = (
        differing != 0
        and int(bbox["width"]) <= width // 2
        and (
            int(bbox["height"]) <= height // 2
            or (
                touches_vertical_edge
                and int(bbox["height"]) <= height * 3 // 4
            )
        )
    )
    visible = bool(result["bounded_difference"]) and edge_clipped_localized
    eliminated = differing == 0
    classification = (
        "visible_with_resolved_raster_state"
        if visible
        else "eliminated_by_resolved_raster_state"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-900",
            "classification": classification,
            "touches_vertical_edge": touches_vertical_edge,
            "edge_clipped_localized": edge_clipped_localized,
            "visible_with_resolved_raster_state": visible,
            "eliminated_by_resolved_raster_state": eliminated,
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
