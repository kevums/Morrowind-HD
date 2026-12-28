#!/usr/bin/env python3
"""Verify WP1006 same-submit frozen cloud framebuffer contribution."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "8c9cf4413e2edaf945aea9fc3d037565d0ca68ff29a05dbc4056dd1f144e81df"
EXPECTED_LINKED_ELF_SHA256 = "6aaf3829f56191463f9ee0f03fa89b7dbd612d000c0e30a850b2a3e3d3981b16"
CONFIG_PREFIX = "OPENMW_PS3_WP1006_CLOUD_FROZEN_AB "
RESULT_PREFIX = "OPENMW_PS3_WP1006_CLOUD_FROZEN_AB_RESULT "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_record(line: str, prefix: str) -> dict[str, str]:
    record: dict[str, str] = {}
    for token in line[len(prefix) :].split():
        key, value = token.split("=", 1)
        if key in record:
            raise ValueError(f"duplicate key: {key}")
        record[key] = value
    if record.get("schema") != "1":
        raise ValueError("unexpected schema")
    return record


def records(text: str, prefix: str) -> list[dict[str, str]]:
    return [
        parse_record(line, prefix)
        for line in text.splitlines()
        if line.startswith(prefix)
    ]


def integer(record: dict[str, str], key: str) -> int:
    return int(record[key])


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    parts = path.read_bytes().split(b"\n", 3)
    if len(parts) != 4 or parts[0] != b"P6" or parts[2] != b"255":
        raise ValueError(f"invalid P6 header: {path}")
    width, height = (int(value) for value in parts[1].split())
    payload = parts[3]
    if len(payload) != width * height * 3:
        raise ValueError(f"invalid P6 payload size: {path}")
    return width, height, payload


def fnv1a64(payload: bytes) -> int:
    value = 1469598103934665603
    for byte in payload:
        value ^= byte
        value = (value * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return value


def pixel_delta(
    control: bytes, compensated: bytes, width: int, height: int
) -> dict[str, object]:
    changed = 0
    channel_delta_sum = 0
    maximum_channel_delta = 0
    minimum_x = width
    minimum_y = height
    maximum_x = -1
    maximum_y = -1
    for offset in range(0, len(control), 3):
        first = control[offset : offset + 3]
        second = compensated[offset : offset + 3]
        deltas = [abs(a - b) for a, b in zip(first, second, strict=True)]
        channel_delta_sum += sum(deltas)
        maximum_channel_delta = max(maximum_channel_delta, *deltas)
        if first == second:
            continue
        changed += 1
        pixel = offset // 3
        x = pixel % width
        y = pixel // width
        minimum_x = min(minimum_x, x)
        minimum_y = min(minimum_y, y)
        maximum_x = max(maximum_x, x)
        maximum_y = max(maximum_y, y)
    bounds = None
    if changed:
        bounds = [minimum_x, minimum_y, maximum_x, maximum_y]
    return {
        "changed_pixels": changed,
        "total_pixels": width * height,
        "changed_fraction": changed / (width * height),
        "difference_bounds": bounds,
        "mean_absolute_channel_delta": channel_delta_sum / len(control),
        "maximum_channel_delta": maximum_channel_delta,
    }


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-door-transition-frame.ppm"
    marker_path = evidence_dir / "cloud-frozen-ab.txt"
    control_path = evidence_dir / "cloud-frozen-control.ppm"
    compensated_path = evidence_dir / "cloud-frozen-compensated.ppm"
    raster_path = evidence_dir / "cloud-raster-candidates.txt"
    native_path = evidence_dir / "sky-native-submission.txt"
    for path in (
        result_path,
        tty_path,
        frame_path,
        marker_path,
        control_path,
        compensated_path,
        raster_path,
        native_path,
        BACKEND_SOURCE,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    marker_text = marker_path.read_text(encoding="utf-8")
    raster_text = raster_path.read_text(encoding="utf-8")
    native_text = native_path.read_text(encoding="utf-8")
    configs = records(tty, CONFIG_PREFIX)
    results = records(marker_text, RESULT_PREFIX)
    raster_draws = records(raster_text, RASTER_PREFIX)
    native_draws = records(native_text, NATIVE_DRAW_PREFIX)
    result = results[0] if len(results) == 1 else {}
    raster = raster_draws[0] if len(raster_draws) == 1 else {}

    control_width, control_height, control = read_ppm(control_path)
    compensated_width, compensated_height, compensated = read_ppm(compensated_path)
    control_hash = fnv1a64(control)
    compensated_hash = fnv1a64(compensated)
    delta = pixel_delta(control, compensated, control_width, control_height)

    sentinels = set(stage.get("enabled_sentinels", []))
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1006"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_frozen_pixel_ab_expected_pass") == 2
        and stage.get("cloud_frozen_pixel_ab_same_submit") is True
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1004-cloud-raster-candidates.enabled" in sentinels
        and "wp1006-cloud-frozen-pixel-ab.enabled" in sentinels
        and "wp1005-cloud-front-face-compensation.enabled" not in sentinels
        and "wp1002-suppress-clouds.enabled" not in sentinels
    )
    checks["ordinary_supported_route"] = (
        base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("passed") is True
        and base.get("wp961_gate_passed") is True
        and base.get("wp961_destination_grid_x") == 16
        and base.get("wp961_destination_grid_y") == 4
        and base.get("wp961_post_transition_frame_world_draws") == 11
        and base.get("fatal_lines") == 0
        and base.get("cell_enomem_lines") == 0
    )
    checks["one_enabled_one_shot_record"] = (
        len(configs) == 1
        and integer(configs[0], "enabled") == 1
        and len(results) == 1
    )
    checks["same_packet_front_face_pair"] = (
        integer(result, "same_packet") == 1
        and integer(result, "source_front_winding") == 0
        and integer(result, "compensated_front_winding") == 1
        and integer(result, "cull_mode") == 2
        and integer(result, "geometry") > 0
        and integer(result, "texture") > 0
    )
    checks["both_bounded_readbacks_captured"] = (
        integer(result, "control_captured") == 1
        and integer(result, "compensated_captured") == 1
        and control_width == compensated_width == integer(result, "width") == 1280
        and control_height == compensated_height == integer(result, "height") == 720
    )
    checks["runtime_hashes_match_exact_ppm_payloads"] = (
        int(result["control_hash"], 16) == control_hash
        and int(result["compensated_hash"], 16) == compensated_hash
    )
    checks["same_submit_compensation_produces_zero_pixels"] = (
        control_hash == compensated_hash
        and int(delta["changed_pixels"]) == 0
        and int(delta["maximum_channel_delta"]) == 0
        and delta["difference_bounds"] is None
    )
    checks["uncompensated_source_is_fully_culled"] = (
        len(raster_draws) == 1
        and integer(raster, "visible_triangles") == 21
        and integer(raster, "culled") == 21
        and integer(raster, "raster_candidates") == 0
        and integer(raster, "visible_alpha_triangles") == 21
    )
    checks["cloud_reaches_native_backend"] = (
        len(native_draws) == 2
        and [integer(record, "sky_pass") for record in native_draws] == [0, 2]
        and all(integer(record, "submitted") == 1 for record in native_draws)
        and integer(native_draws[1], "vertices") == 65
        and integer(native_draws[1], "indices") == 336
    )
    backend = BACKEND_SOURCE.read_text(encoding="utf-8")
    checks["release_disabled_exact_draw_readback_boundary"] = all(
        marker in backend
        for marker in (
            "wp1006-cloud-frozen-pixel-ab.enabled",
            "static const bool wp1006Enabled",
            "const auto drawSky",
            "Wp1006CloudFrozenControlImagePath",
            "Wp1006CloudFrozenCompensatedImagePath",
            "same_packet=1",
            "GCM_TRANSFER_LOCAL_TO_MAIN",
            "rsxSetFrontFace",
        )
    )
    checks["valid_frame_and_no_fatal"] = (
        frame_path.stat().st_size == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
        and not any(
            marker.casefold() in tty.casefold()
            for marker in (
                "OPENMW_PS3_FATAL",
                "Segmentation fault",
                "Unhandled exception",
                "std::bad_alloc",
            )
        )
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1006",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": (
            "same_submit_front_face_compensation_changes_zero_full_frame_pixels"
        ),
        "evidence": str(evidence_dir),
        "same_submit_contract": {
            "same_packet": True,
            "geometry_handle": integer(result, "geometry"),
            "texture_handle": integer(result, "texture"),
            "source_front_winding": "counter_clockwise",
            "compensated_front_winding": "clockwise",
            "cull_mode": "back",
            "width": control_width,
            "height": control_height,
            "control_fnv1a64": f"{control_hash:016x}",
            "compensated_fnv1a64": f"{compensated_hash:016x}",
        },
        "pixel_comparison": delta,
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": sha256_file(frame_path),
        "tty_sha256": sha256_file(tty_path),
        "marker_sha256": sha256_file(marker_path),
        "control_ppm_sha256": sha256_file(control_path),
        "compensated_ppm_sha256": sha256_file(compensated_path),
        "front_face_compensation_pixel_effect_observed": False,
        "cloud_pass_framebuffer_contribution_proved": False,
        "correct_cloud_pixels_claimed": False,
        "correct_sky_rendering_claimed": False,
        "correct_exterior_rendering_claimed": False,
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "same_submit_back_cull_vs_cull_disabled_full_frame_ab",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--stage-result", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.evidence_dir, args.stage_result)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
