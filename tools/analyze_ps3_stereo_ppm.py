#!/usr/bin/env python3
"""Verify PS3 stereo eye images and optional fixed-UI correspondence."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def read_p6(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    cursor = 0
    tokens: list[bytes] = []
    while len(tokens) < 4:
        while cursor < len(data) and data[cursor] in b" \t\r\n":
            cursor += 1
        if cursor < len(data) and data[cursor] == ord("#"):
            while cursor < len(data) and data[cursor] not in b"\r\n":
                cursor += 1
            continue
        begin = cursor
        while cursor < len(data) and data[cursor] not in b" \t\r\n":
            cursor += 1
        if begin == cursor:
            raise ValueError("truncated PPM header")
        tokens.append(data[begin:cursor])
    if tokens[0] != b"P6":
        raise ValueError("only binary P6 PPM images are supported")
    width, height, maximum = map(int, tokens[1:])
    if width <= 0 or height <= 0 or maximum != 255:
        raise ValueError("invalid PPM dimensions or maximum component")
    if cursor >= len(data) or data[cursor] not in b" \t\r\n":
        raise ValueError("PPM header is not terminated")
    if data[cursor:cursor + 2] == b"\r\n":
        cursor += 2
    else:
        cursor += 1
    pixels = data[cursor:]
    expected = width * height * 3
    if len(pixels) != expected:
        raise ValueError(
            f"PPM pixel payload is {len(pixels)} bytes; expected {expected}"
        )
    return width, height, pixels


def split_side_by_side(width: int, height: int, pixels: bytes) -> tuple[bytes, bytes]:
    if width % 2:
        raise ValueError("side-by-side image width must be even")
    eye_width = width // 2
    row_bytes = width * 3
    eye_row_bytes = eye_width * 3
    left = bytearray(eye_row_bytes * height)
    right = bytearray(eye_row_bytes * height)
    for row in range(height):
        source = row * row_bytes
        destination = row * eye_row_bytes
        left[destination:destination + eye_row_bytes] = pixels[
            source:source + eye_row_bytes
        ]
        right[destination:destination + eye_row_bytes] = pixels[
            source + eye_row_bytes:source + row_bytes
        ]
    return bytes(left), bytes(right)


def eye_metrics(pixels: bytes) -> dict[str, object]:
    colors = Counter(zip(pixels[0::3], pixels[1::3], pixels[2::3]))
    pixel_count = len(pixels) // 3
    dominant_color, dominant_pixels = colors.most_common(1)[0]
    return {
        "pixels": pixel_count,
        "unique_colors": len(colors),
        "dominant_color_rgb": list(dominant_color),
        "dominant_pixels": dominant_pixels,
        "dominant_fraction": dominant_pixels / pixel_count,
        "non_dominant_pixels": pixel_count - dominant_pixels,
    }


def fixed_ui_candidate_mask(
    pixels: bytes, width: int, height: int
) -> bytearray:
    """Select high-chroma HUD pixels in the lower quarter of an eye image."""
    mask = bytearray(width * height)
    first_row = height * 3 // 4
    for y in range(first_row, height):
        for x in range(width):
            pixel = y * width + x
            offset = pixel * 3
            red, green, blue = pixels[offset:offset + 3]
            maximum = max(red, green, blue)
            minimum = min(red, green, blue)
            if maximum >= 60 and maximum - minimum >= 40:
                mask[pixel] = 1
    return mask


def analyze(
    path: Path,
    expected_width: int,
    expected_height: int,
    minimum_unique_colors: int,
    maximum_dominant_fraction: float,
    minimum_eye_difference: float,
    minimum_fixed_ui_candidate_pixels: int = 0,
    minimum_fixed_ui_overlap: float = 0.0,
) -> dict[str, object]:
    width, height, pixels = read_p6(path)
    left, right = split_side_by_side(width, height, pixels)
    left_metrics = eye_metrics(left)
    right_metrics = eye_metrics(right)
    eye_pixels = len(left) // 3
    matching_pixels = sum(
        left[offset:offset + 3] == right[offset:offset + 3]
        for offset in range(0, len(left), 3)
    )
    difference_fraction = 1.0 - matching_pixels / eye_pixels
    dimensions_passed = width == expected_width and height == expected_height
    left_passed = (
        left_metrics["unique_colors"] >= minimum_unique_colors
        and left_metrics["dominant_fraction"] <= maximum_dominant_fraction
    )
    right_passed = (
        right_metrics["unique_colors"] >= minimum_unique_colors
        and right_metrics["dominant_fraction"] <= maximum_dominant_fraction
    )
    disparity_passed = difference_fraction >= minimum_eye_difference
    eye_width = width // 2
    left_ui_mask = fixed_ui_candidate_mask(left, eye_width, height)
    right_ui_mask = fixed_ui_candidate_mask(right, eye_width, height)
    left_ui_candidates = sum(left_ui_mask)
    right_ui_candidates = sum(right_ui_mask)
    matching_ui_candidates = sum(
        left_candidate and right_candidate
        for left_candidate, right_candidate in zip(left_ui_mask, right_ui_mask)
    )
    smaller_ui_candidate_count = min(
        left_ui_candidates, right_ui_candidates
    )
    fixed_ui_overlap = (
        matching_ui_candidates / smaller_ui_candidate_count
        if smaller_ui_candidate_count else 0.0
    )
    fixed_ui_correspondence_passed = (
        left_ui_candidates >= minimum_fixed_ui_candidate_pixels
        and right_ui_candidates >= minimum_fixed_ui_candidate_pixels
        and fixed_ui_overlap >= minimum_fixed_ui_overlap
    )
    return {
        "schema_version": 2,
        "path": str(path.resolve()),
        "width": width,
        "height": height,
        "eye_width": width // 2,
        "eye_height": height,
        "left": left_metrics,
        "right": right_metrics,
        "eye_matching_pixels": matching_pixels,
        "eye_difference_fraction": difference_fraction,
        "left_fixed_ui_candidate_pixels": left_ui_candidates,
        "right_fixed_ui_candidate_pixels": right_ui_candidates,
        "matching_fixed_ui_candidate_pixels": matching_ui_candidates,
        "fixed_ui_overlap_fraction": fixed_ui_overlap,
        "thresholds": {
            "expected_width": expected_width,
            "expected_height": expected_height,
            "minimum_unique_colors": minimum_unique_colors,
            "maximum_dominant_fraction": maximum_dominant_fraction,
            "minimum_eye_difference": minimum_eye_difference,
            "minimum_fixed_ui_candidate_pixels": (
                minimum_fixed_ui_candidate_pixels
            ),
            "minimum_fixed_ui_overlap": minimum_fixed_ui_overlap,
        },
        "dimensions_passed": dimensions_passed,
        "left_eye_image_passed": left_passed,
        "right_eye_image_passed": right_passed,
        "stereo_disparity_passed": disparity_passed,
        "fixed_ui_correspondence_passed": fixed_ui_correspondence_passed,
        "passed": dimensions_passed and left_passed and right_passed
        and disparity_passed and fixed_ui_correspondence_passed,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--expected-width", type=int, default=1920)
    parser.add_argument("--expected-height", type=int, default=1080)
    parser.add_argument("--minimum-unique-colors", type=int, default=256)
    parser.add_argument("--maximum-dominant-fraction", type=float, default=0.95)
    parser.add_argument("--minimum-eye-difference", type=float, default=0.001)
    parser.add_argument(
        "--minimum-fixed-ui-candidate-pixels", type=int, default=0
    )
    parser.add_argument("--minimum-fixed-ui-overlap", type=float, default=0.0)
    args = parser.parse_args()
    try:
        result = analyze(
            args.image,
            args.expected_width,
            args.expected_height,
            args.minimum_unique_colors,
            args.maximum_dominant_fraction,
            args.minimum_eye_difference,
            args.minimum_fixed_ui_candidate_pixels,
            args.minimum_fixed_ui_overlap,
        )
    except (OSError, ValueError) as error:
        result = {
            "schema_version": 1,
            "path": str(args.image.resolve()),
            "error": str(error),
            "passed": False,
        }
    encoded = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
