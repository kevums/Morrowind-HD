#!/usr/bin/env python3
"""Compare WP-911 constant COLOR0 with WP-912 vertex-color input output."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

try:
    from verify_remote_actor_ab_frames_wp898 import read_ppm
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import read_ppm


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(constant_path: Path, vertex_color_path: Path) -> dict[str, object]:
    width, height, constant = read_ppm(constant_path)
    other_width, other_height, vertex_color = read_ppm(vertex_color_path)
    dimensions_match = (width, height) == (other_width, other_height)
    pixel_count = min(width * height, other_width * other_height)
    differing = sum(
        constant[index * 3 : index * 3 + 3]
        != vertex_color[index * 3 : index * 3 + 3]
        for index in range(pixel_count)
    )
    constant_hash = sha256(constant_path)
    vertex_color_hash = sha256(vertex_color_path)
    passed = dimensions_match and differing == 0 and constant_hash == vertex_color_hash
    return {
        "schema_version": 1,
        "work_package": "WP-912",
        "classification": (
            "general_vertex_color_input_matches_constant_color0"
            if passed else "inconclusive"
        ),
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "differing_pixels": differing,
        "constant_color0_present_sha256": constant_hash,
        "vertex_color_present_sha256": vertex_color_hash,
        "ordinary_single_player_owner_world_visible": False,
        "production_worldlit_input_layout_cleared": False,
        "physical_ps3_evidence": False,
        "passed": passed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--constant-color0", type=Path, required=True)
    parser.add_argument("--vertex-color", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.constant_color0, args.vertex_color)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
