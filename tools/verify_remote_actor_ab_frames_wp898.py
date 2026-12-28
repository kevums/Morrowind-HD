#!/usr/bin/env python3
"""Verify the controlled WP-898 actor-present/actor-suppressed frame pair."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    cursor = 0

    def token() -> bytes:
        nonlocal cursor
        while cursor < len(data):
            if data[cursor] == ord("#"):
                while cursor < len(data) and data[cursor] not in (10, 13):
                    cursor += 1
            elif chr(data[cursor]).isspace():
                cursor += 1
            else:
                break
        start = cursor
        while cursor < len(data) and not chr(data[cursor]).isspace():
            cursor += 1
        if start == cursor:
            raise ValueError(f"truncated PPM header: {path}")
        return data[start:cursor]

    if token() != b"P6":
        raise ValueError(f"not a binary PPM: {path}")
    width = int(token())
    height = int(token())
    maximum = int(token())
    if width <= 0 or height <= 0 or maximum != 255:
        raise ValueError(f"unsupported PPM geometry: {path}")
    if cursor >= len(data) or not chr(data[cursor]).isspace():
        raise ValueError(f"missing PPM payload separator: {path}")
    if data[cursor] == 13 and cursor + 1 < len(data) and data[cursor + 1] == 10:
        cursor += 2
    else:
        cursor += 1
    pixels = data[cursor:]
    expected = width * height * 3
    if len(pixels) != expected:
        raise ValueError(
            f"PPM payload size mismatch: {path}: {len(pixels)} != {expected}"
        )
    return width, height, pixels


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    width, height, present = read_ppm(present_path)
    absent_width, absent_height, absent = read_ppm(absent_path)
    dimensions_match = (width, height) == (absent_width, absent_height)
    if not dimensions_match:
        return {
            "schema_version": 1,
            "passed": False,
            "dimensions_match": False,
            "present_dimensions": [width, height],
            "absent_dimensions": [absent_width, absent_height],
        }

    differing_pixels = 0
    rgb_absolute_delta = 0
    minimum_x = width
    minimum_y = height
    maximum_x = -1
    maximum_y = -1
    world_region_differing_pixels = 0
    world_region_height = height * 3 // 4
    for index in range(width * height):
        offset = index * 3
        before = present[offset : offset + 3]
        after = absent[offset : offset + 3]
        if before == after:
            continue
        differing_pixels += 1
        x = index % width
        y = index // width
        minimum_x = min(minimum_x, x)
        minimum_y = min(minimum_y, y)
        maximum_x = max(maximum_x, x)
        maximum_y = max(maximum_y, y)
        if y < world_region_height:
            world_region_differing_pixels += 1
        rgb_absolute_delta += sum(abs(a - b) for a, b in zip(before, after))

    total_pixels = width * height
    bounded_difference = 8 <= differing_pixels <= total_pixels // 4
    world_region_fraction = (
        world_region_differing_pixels / differing_pixels
        if differing_pixels
        else 0.0
    )
    bbox = (
        {
            "x": minimum_x,
            "y": minimum_y,
            "width": maximum_x - minimum_x + 1,
            "height": maximum_y - minimum_y + 1,
        }
        if differing_pixels
        else {"x": 0, "y": 0, "width": 0, "height": 0}
    )
    spatially_localized = differing_pixels != 0 and (
        bbox["width"] <= width // 2 and bbox["height"] <= height // 2
    )
    return {
        "schema_version": 1,
        "passed": dimensions_match and bounded_difference and spatially_localized,
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "total_pixels": total_pixels,
        "differing_pixels": differing_pixels,
        "differing_fraction": differing_pixels / total_pixels,
        "rgb_absolute_delta": rgb_absolute_delta,
        "bounding_box": bbox,
        "world_region_height": world_region_height,
        "world_region_differing_pixels": world_region_differing_pixels,
        "world_region_fraction": world_region_fraction,
        "bounded_difference": bounded_difference,
        "spatially_localized": spatially_localized,
        "present_sha256": hashlib.sha256(present_path.read_bytes()).hexdigest(),
        "absent_sha256": hashlib.sha256(absent_path.read_bytes()).hexdigest(),
    }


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
