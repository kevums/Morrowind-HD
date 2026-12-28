#!/usr/bin/env python3
"""Independently verify a deterministic WP-800 P6 framebuffer capture."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


PPM_HEADER = re.compile(br"P6\n([1-9][0-9]*) ([1-9][0-9]*)\n255\n")
FNV1A64_OFFSET = 1_469_598_103_934_665_603
FNV1A64_PRIME = 1_099_511_628_211
FNV1A64_MASK = (1 << 64) - 1
# The legal triangle is ambient-only at 0.08, so a saturated primary vertex
# resolves to about 20 summed RGB units. Values at or below 16 remain near-black.
NONBLACK_LUMA_THRESHOLD = 16
BRIGHT_LUMA_THRESHOLD = 600


def analyze_ppm(
    data: bytes,
    *,
    expected_width: int = 1280,
    expected_height: int = 720,
    world_region_numerator: int = 3,
    world_region_denominator: int = 4,
) -> dict[str, object]:
    match = PPM_HEADER.match(data)
    if match is None:
        raise ValueError("capture is not a canonical binary P6 PPM")
    width = int(match.group(1))
    height = int(match.group(2))
    header_bytes = match.end()
    pixels = memoryview(data)[header_bytes:]
    expected_pixel_bytes = width * height * 3
    if len(pixels) != expected_pixel_bytes:
        raise ValueError(
            f"PPM pixel payload is {len(pixels)} bytes; expected {expected_pixel_bytes}"
        )
    if (
        world_region_numerator <= 0
        or world_region_denominator <= 0
        or world_region_numerator > world_region_denominator
    ):
        raise ValueError("invalid world-region ratio")

    world_region_height = height * world_region_numerator // world_region_denominator
    if world_region_height == 0:
        raise ValueError("world region is empty")

    first = bytes(pixels[:3])
    different_pixels = 0
    nonblack_pixels = 0
    bright_pixels = 0
    minimum_luma = 3 * 255
    maximum_luma = 0
    world_region_nonblack_pixels = 0
    world_region_bright_pixels = 0
    world_region_minimum_luma = 3 * 255
    world_region_maximum_luma = 0
    world_bounds: list[int] | None = None
    image_hash = FNV1A64_OFFSET

    for pixel_offset in range(0, len(pixels), 3):
        red = pixels[pixel_offset]
        green = pixels[pixel_offset + 1]
        blue = pixels[pixel_offset + 2]
        for component in (red, green, blue):
            image_hash ^= component
            image_hash = image_hash * FNV1A64_PRIME & FNV1A64_MASK

        if bytes((red, green, blue)) != first:
            different_pixels += 1
        luma = red + green + blue
        minimum_luma = min(minimum_luma, luma)
        maximum_luma = max(maximum_luma, luma)
        if luma > NONBLACK_LUMA_THRESHOLD:
            nonblack_pixels += 1
        if luma >= BRIGHT_LUMA_THRESHOLD:
            bright_pixels += 1

        pixel_index = pixel_offset // 3
        y, x = divmod(pixel_index, width)
        if y >= world_region_height:
            continue
        world_region_minimum_luma = min(world_region_minimum_luma, luma)
        world_region_maximum_luma = max(world_region_maximum_luma, luma)
        if luma > NONBLACK_LUMA_THRESHOLD:
            world_region_nonblack_pixels += 1
            if world_bounds is None:
                world_bounds = [x, y, x, y]
            else:
                world_bounds[0] = min(world_bounds[0], x)
                world_bounds[1] = min(world_bounds[1], y)
                world_bounds[2] = max(world_bounds[2], x)
                world_bounds[3] = max(world_bounds[3], y)
        if luma >= BRIGHT_LUMA_THRESHOLD:
            world_region_bright_pixels += 1

    dimensions_match = width == expected_width and height == expected_height
    passed = (
        dimensions_match
        and different_pixels > 0
        and nonblack_pixels > 0
        and maximum_luma > minimum_luma
        and world_region_nonblack_pixels > 0
        and world_region_maximum_luma > world_region_minimum_luma
    )
    return {
        "schema_version": 1,
        "valid": True,
        "passed": passed,
        "width": width,
        "height": height,
        "dimensions_match": dimensions_match,
        "header_bytes": header_bytes,
        "image_bytes": len(data),
        "pixel_count": width * height,
        "first_rgb": first.hex(),
        "different_pixels": different_pixels,
        "nonblack_pixels": nonblack_pixels,
        "bright_pixels": bright_pixels,
        "min_luma": minimum_luma,
        "max_luma": maximum_luma,
        "fnv1a64": f"{image_hash:016x}",
        "sha256": hashlib.sha256(data).hexdigest(),
        "world_region_height": world_region_height,
        "world_region_pixels": width * world_region_height,
        "world_region_nonblack_pixels": world_region_nonblack_pixels,
        "world_region_bright_pixels": world_region_bright_pixels,
        "world_region_min_luma": world_region_minimum_luma,
        "world_region_max_luma": world_region_maximum_luma,
        "world_region_bounds": world_bounds,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--expected-width", type=int, default=1280)
    parser.add_argument("--expected-height", type=int, default=720)
    parser.add_argument("--world-region-numerator", type=int, default=3)
    parser.add_argument("--world-region-denominator", type=int, default=4)
    args = parser.parse_args()

    try:
        result = analyze_ppm(
            args.image.read_bytes(),
            expected_width=args.expected_width,
            expected_height=args.expected_height,
            world_region_numerator=args.world_region_numerator,
            world_region_denominator=args.world_region_denominator,
        )
    except (OSError, ValueError) as error:
        result = {
            "schema_version": 1,
            "valid": False,
            "passed": False,
            "error": str(error),
        }
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
