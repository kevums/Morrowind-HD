#!/usr/bin/env python3
"""Compare cache-only CPU and RPCS3 NIF renders without retaining either image."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


BACKGROUND = np.asarray([14, 11, 10], dtype=np.int16)
MASK_TOLERANCE = 3


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bbox(mask: np.ndarray) -> list[int]:
    ys, xs = np.where(mask)
    if xs.size == 0:
        raise ValueError("render contains no foreground pixels")
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def centroid(mask: np.ndarray) -> list[float]:
    ys, xs = np.where(mask)
    return [float(xs.mean()), float(ys.mean())]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("reference", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--background-rgb",
        type=int,
        nargs=3,
        metavar=("R", "G", "B"),
        default=BACKGROUND.tolist(),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    reference_image = Image.open(args.reference).convert("RGB")
    actual_source = Image.open(args.actual).convert("RGB")
    actual_image = actual_source.resize(reference_image.size, Image.Resampling.BOX)
    reference = np.asarray(reference_image, dtype=np.uint8)
    actual = np.asarray(actual_image, dtype=np.uint8)
    background = np.asarray(args.background_rgb, dtype=np.int16)
    if np.any(background < 0) or np.any(background > 255):
        raise ValueError("background RGB components must be in [0, 255]")

    reference_mask = np.max(np.abs(reference.astype(np.int16) - background), axis=2) > MASK_TOLERANCE
    actual_mask = np.max(np.abs(actual.astype(np.int16) - background), axis=2) > MASK_TOLERANCE
    intersection = reference_mask & actual_mask
    union = reference_mask | actual_mask
    if not np.any(intersection):
        raise ValueError("reference and actual silhouettes do not intersect")

    reference_bbox = bbox(reference_mask)
    actual_bbox = bbox(actual_mask)
    reference_centroid = centroid(reference_mask)
    actual_centroid = centroid(actual_mask)
    silhouette_iou = float(intersection.sum() / union.sum())
    bbox_max_delta = max(abs(left - right) for left, right in zip(reference_bbox, actual_bbox))
    centroid_distance = float(np.linalg.norm(
        np.asarray(reference_centroid) - np.asarray(actual_centroid)
    ))
    union_rgb_mae = float(
        np.abs(reference.astype(np.float64) - actual.astype(np.float64))[union].mean() / 255.0
    )
    weights = np.asarray([0.2126, 0.7152, 0.0722])
    reference_luminance = reference[intersection] @ weights
    actual_luminance = actual[intersection] @ weights
    luminance_correlation = float(np.corrcoef(reference_luminance, actual_luminance)[0, 1])

    thresholds = {
        "minimum_silhouette_iou": 0.90,
        "maximum_bbox_delta_pixels": 2,
        "maximum_centroid_distance_pixels": 2.0,
        "maximum_union_rgb_mae": 0.06,
        "minimum_luminance_correlation": 0.70,
    }
    checks = {
        "silhouette_iou": silhouette_iou >= thresholds["minimum_silhouette_iou"],
        "bbox_delta": bbox_max_delta <= thresholds["maximum_bbox_delta_pixels"],
        "centroid_distance": centroid_distance <= thresholds["maximum_centroid_distance_pixels"],
        "union_rgb_mae": union_rgb_mae <= thresholds["maximum_union_rgb_mae"],
        "luminance_correlation": luminance_correlation
        >= thresholds["minimum_luminance_correlation"],
    }
    result = {
        "schema": 1,
        "passed": all(checks.values()),
        "comparison_size": list(reference_image.size),
        "source_size": list(actual_source.size),
        "mask_background_rgb": background.tolist(),
        "mask_tolerance": MASK_TOLERANCE,
        "reference_sha256": sha256(args.reference),
        "actual_sha256": sha256(args.actual),
        "metrics": {
            "reference_foreground_pixels": int(reference_mask.sum()),
            "actual_foreground_pixels": int(actual_mask.sum()),
            "silhouette_iou": silhouette_iou,
            "reference_bbox": reference_bbox,
            "actual_bbox": actual_bbox,
            "bbox_max_delta_pixels": bbox_max_delta,
            "reference_centroid": reference_centroid,
            "actual_centroid": actual_centroid,
            "centroid_distance_pixels": centroid_distance,
            "union_rgb_mae": union_rgb_mae,
            "luminance_correlation": luminance_correlation,
        },
        "thresholds": thresholds,
        "checks": checks,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        "OPENMW_PS3_NIF_IMAGE_COMPARE "
        f"passed={int(result['passed'])} iou={silhouette_iou:.6f} "
        f"bbox_delta={bbox_max_delta} centroid_distance={centroid_distance:.6f} "
        f"rgb_mae={union_rgb_mae:.6f} luminance_correlation={luminance_correlation:.6f}"
    )
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
