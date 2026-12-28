#!/usr/bin/env python3
"""Classify the WP-902 ordinary-material-and-lighting actor A/B."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_remote_actor_raster_state_frames_wp900 import verify as verify_wp900
except ModuleNotFoundError:
    from tools.verify_remote_actor_raster_state_frames_wp900 import (
        verify as verify_wp900,
    )


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    result = verify_wp900(present_path, absent_path)
    prior = str(result.get("classification", "inconclusive"))
    visible = prior == "visible_with_resolved_raster_state"
    eliminated = prior == "eliminated_by_resolved_raster_state"
    classification = (
        "visible_with_ordinary_material_and_lighting"
        if visible
        else "eliminated_by_ordinary_material_and_lighting"
        if eliminated
        else "inconclusive"
    )
    result.update(
        {
            "work_package": "WP-902",
            "classification": classification,
            "visible_with_ordinary_material_and_lighting": visible,
            "eliminated_by_ordinary_material_and_lighting": eliminated,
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
