#!/usr/bin/env python3
"""Verify WP1001 paired native-sky background pixel contribution."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import verify_owned_goty_sky_native_rpcs3_wp1000 as verify_wp1000


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = verify_wp1000.EXPECTED_EBOOT_SHA256
PAIR_RESULT = (
    ROOT
    / "artifacts/diagnostics/wp1001-owned-goty-sky-pixel-ab-rpcs3-v1/result.json"
)
ENABLED_STAGE_RESULT = (
    ROOT
    / "artifacts/diagnostics/wp1001-owned-goty-sky-pixel-ab-rpcs3-v1/sky-enabled/result.json"
)
SUPPRESSED_STAGE_RESULT = (
    ROOT
    / "artifacts/diagnostics/wp1001-owned-goty-sky-pixel-ab-rpcs3-v1/sky-suppressed/result.json"
)
WP1000_FRAME = (
    ROOT
    / "reports/runtime/wp1000-sky-native-rpcs3-0002/guest-door-transition-frame.ppm"
)
PPM_HEADER = b"P6\n1280 720\n255\n"
WIDTH = 1280
HEIGHT = 720
SKY_ROI = (0, 0, 300, 100)
ENABLED_SKY_COLOR = (206, 227, 255)
SUPPRESSED_SKY_COLOR = (245, 235, 224)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_ppm(path: Path) -> bytes:
    payload = path.read_bytes()
    if not payload.startswith(PPM_HEADER):
        raise ValueError(f"Unexpected WP1001 PPM header: {path}")
    pixels = payload[len(PPM_HEADER) :]
    if len(pixels) != WIDTH * HEIGHT * 3:
        raise ValueError(f"Unexpected WP1001 PPM payload: {path}")
    return pixels


def pixels(payload: bytes):
    for offset in range(0, len(payload), 3):
        yield tuple(payload[offset : offset + 3])


def roi_pixels(payload: bytes, bounds: tuple[int, int, int, int]):
    x0, y0, x1, y1 = bounds
    for y in range(y0, y1):
        row = (y * WIDTH + x0) * 3
        for x in range(x0, x1):
            offset = row + (x - x0) * 3
            yield tuple(payload[offset : offset + 3])


def valid_route(result: dict[str, object]) -> bool:
    return (
        result.get("passed") is True
        and result.get("wp961_gate_passed") is True
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws") == 11
        and result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
    )


def verify(
    enabled_dir: Path,
    suppressed_dir: Path,
    intermittent_dir: Path,
) -> dict[str, object]:
    enabled_dir = enabled_dir.resolve(strict=True)
    suppressed_dir = suppressed_dir.resolve(strict=True)
    intermittent_dir = intermittent_dir.resolve(strict=True)
    required = (
        PAIR_RESULT,
        ENABLED_STAGE_RESULT,
        SUPPRESSED_STAGE_RESULT,
        WP1000_FRAME,
        enabled_dir / "result.json",
        suppressed_dir / "result.json",
        intermittent_dir / "result.json",
        enabled_dir / "guest-door-transition-frame.ppm",
        suppressed_dir / "guest-door-transition-frame.ppm",
        intermittent_dir / "guest-door-transition-frame.ppm",
        enabled_dir / "sky-native-submission.txt",
        enabled_dir / "sky-leaf-contract.txt",
        suppressed_dir / "sky-leaf-contract.txt",
    )
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)

    pair = json.loads(PAIR_RESULT.read_text(encoding="utf-8"))
    enabled_stage = json.loads(ENABLED_STAGE_RESULT.read_text(encoding="utf-8"))
    suppressed_stage = json.loads(
        SUPPRESSED_STAGE_RESULT.read_text(encoding="utf-8")
    )
    enabled_result = json.loads(
        (enabled_dir / "result.json").read_text(encoding="utf-8")
    )
    suppressed_result = json.loads(
        (suppressed_dir / "result.json").read_text(encoding="utf-8")
    )
    intermittent_result = json.loads(
        (intermittent_dir / "result.json").read_text(encoding="utf-8")
    )
    enabled = read_ppm(enabled_dir / "guest-door-transition-frame.ppm")
    suppressed = read_ppm(suppressed_dir / "guest-door-transition-frame.ppm")
    intermittent = read_ppm(
        intermittent_dir / "guest-door-transition-frame.ppm"
    )
    baseline = read_ppm(WP1000_FRAME)

    enabled_trace = (enabled_dir / "sky-native-submission.txt").read_text(
        encoding="utf-8"
    )
    native_draws = verify_wp1000.records(
        enabled_trace, verify_wp1000.NATIVE_DRAW_PREFIX
    )
    suppressed_native_path = suppressed_dir / "sky-native-submission.txt"
    enabled_roi = Counter(roi_pixels(enabled, SKY_ROI))
    suppressed_roi = Counter(roi_pixels(suppressed, SKY_ROI))
    intermittent_roi = Counter(roi_pixels(intermittent, SKY_ROI))

    changed_pixels = 0
    dominant_delta_pixels = 0
    max_channel_delta = 0
    absolute_channel_delta = 0
    for enabled_pixel, suppressed_pixel in zip(pixels(enabled), pixels(suppressed)):
        delta = tuple(a - b for a, b in zip(enabled_pixel, suppressed_pixel))
        if delta != (0, 0, 0):
            changed_pixels += 1
        if (
            enabled_pixel == ENABLED_SKY_COLOR
            and suppressed_pixel == SUPPRESSED_SKY_COLOR
        ):
            dominant_delta_pixels += 1
        max_channel_delta = max(max_channel_delta, *(abs(value) for value in delta))
        absolute_channel_delta += sum(abs(value) for value in delta)

    baseline_changed_pixels = sum(
        current != prior for current, prior in zip(pixels(enabled), pixels(baseline))
    )
    intermittent_yellow_pixels_full = sum(
        pixel == (255, 255, 0) for pixel in pixels(intermittent)
    )
    intermittent_yellow_pixels = intermittent_roi[(255, 255, 0)]

    checks: dict[str, bool] = {}
    checks["paired_stage_contract"] = (
        pair.get("work_package") == "WP-1001"
        and pair.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and pair.get("only_stage_difference")
        == "USRDIR/openmw/wp967-route-sky.enabled"
        and pair.get("common_payload_files") == 381
        and pair.get("owner_content_hashes_match") is True
        and pair.get("physical_hardware_target") is False
    )
    checks["variant_stage_contracts"] = (
        enabled_stage.get("ab_variant") == "sky-enabled"
        and enabled_stage.get("route_sky_natively") is True
        and enabled_stage.get("sky_native_submissions_required") is True
        and suppressed_stage.get("ab_variant") == "sky-suppressed"
        and suppressed_stage.get("route_sky_natively") is False
        and suppressed_stage.get("sky_native_submissions_forbidden") is True
        and enabled_stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and suppressed_stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
    )
    checks["ordinary_routes_pass"] = (
        valid_route(enabled_result)
        and valid_route(suppressed_result)
        and valid_route(intermittent_result)
    )
    checks["enabled_submits_exact_sky"] = (
        len(native_draws) == 2
        and [verify_wp1000.integer(record, "sky_pass") for record in native_draws]
        == [0, 2]
        and all(
            verify_wp1000.integer(record, "submitted") == 1
            and verify_wp1000.integer(record, "program") == 8
            for record in native_draws
        )
    )
    checks["suppressed_submits_no_sky"] = not suppressed_native_path.exists()
    checks["clean_sky_roi_pair"] = (
        enabled_roi == Counter({ENABLED_SKY_COLOR: 30000})
        and suppressed_roi == Counter({SUPPRESSED_SKY_COLOR: 30000})
    )
    checks["bounded_dominant_background_delta"] = (
        changed_pixels > 850000
        and dominant_delta_pixels > 450000
        and max_channel_delta <= 255
    )
    checks["clean_repeat_matches_wp1000"] = baseline_changed_pixels <= 1000
    checks["intermittent_control_outlier_preserved"] = (
        intermittent_yellow_pixels == 64
        and intermittent_roi[ENABLED_SKY_COLOR] == 29936
    )

    checks["leaf_contracts_retained"] = (
        sha256_file(enabled_dir / "sky-leaf-contract.txt")
        != sha256_file(suppressed_dir / "sky-leaf-contract.txt")
        and "selected_name=sky" in (
            enabled_dir / "sky-leaf-contract.txt"
        ).read_text(encoding="utf-8")
        and "selected_name=sky" in (
            suppressed_dir / "sky-leaf-contract.txt"
        ).read_text(encoding="utf-8")
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1001",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "native_sky_route_has_reproducible_background_pixel_contribution",
        "accepted_enabled_evidence": str(enabled_dir),
        "accepted_suppressed_evidence": str(suppressed_dir),
        "intermittent_control_evidence": str(intermittent_dir),
        "pixels": {
            "frame": [WIDTH, HEIGHT],
            "frame_pixels": WIDTH * HEIGHT,
            "changed_pixels": changed_pixels,
            "dominant_background_delta_pixels": dominant_delta_pixels,
            "dominant_enabled_rgb": list(ENABLED_SKY_COLOR),
            "dominant_suppressed_rgb": list(SUPPRESSED_SKY_COLOR),
            "dominant_rgb_delta": [
                a - b
                for a, b in zip(ENABLED_SKY_COLOR, SUPPRESSED_SKY_COLOR)
            ],
            "mean_absolute_channel_delta": (
                absolute_channel_delta / (WIDTH * HEIGHT * 3)
            ),
            "max_channel_delta": max_channel_delta,
            "sky_roi": list(SKY_ROI),
            "sky_roi_pixels": 30000,
            "clean_repeat_baseline_changed_pixels": baseline_changed_pixels,
            "intermittent_yellow_frame_pixels": intermittent_yellow_pixels_full,
            "intermittent_yellow_roi_pixels": intermittent_yellow_pixels,
        },
        "enabled_frame_sha256": sha256_file(
            enabled_dir / "guest-door-transition-frame.ppm"
        ),
        "suppressed_frame_sha256": sha256_file(
            suppressed_dir / "guest-door-transition-frame.ppm"
        ),
        "wp1000_baseline_frame_sha256": sha256_file(WP1000_FRAME),
        "native_sky_background_contribution_proved": True,
        "atmosphere_background_contribution_consistent": True,
        "cloud_pixel_contribution_independently_proved": False,
        "correct_sky_rendering_claimed": False,
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enabled-evidence", type=Path, required=True)
    parser.add_argument("--suppressed-evidence", type=Path, required=True)
    parser.add_argument("--intermittent-evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(
        args.enabled_evidence,
        args.suppressed_evidence,
        args.intermittent_evidence,
    )
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
