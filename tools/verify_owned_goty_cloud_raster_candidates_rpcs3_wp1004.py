#!/usr/bin/env python3
"""Verify WP1004 cloud winding, cull, and raster-candidate classification."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "631e2ea42c039913d5558b198f00f347e80513ae1177432b537da19d4dd8fc16"
EXPECTED_LINKED_ELF_SHA256 = "52a8512d1262fc32781d9ce555e622ebd03e7096304803a19d2d0e42f885dc11"
CONFIG_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_CANDIDATES "
DRAW_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
SINK_SOURCE = ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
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


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-door-transition-frame.ppm"
    raster_path = evidence_dir / "cloud-raster-candidates.txt"
    contract_path = evidence_dir / "cloud-contract.txt"
    native_path = evidence_dir / "sky-native-submission.txt"
    for path in (
        result_path,
        tty_path,
        frame_path,
        raster_path,
        contract_path,
        native_path,
        SINK_SOURCE,
        BACKEND_SOURCE,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    raster_text = raster_path.read_text(encoding="utf-8")
    native_text = native_path.read_text(encoding="utf-8")
    configs = records(tty, CONFIG_PREFIX)
    draws = records(raster_text, DRAW_PREFIX)
    native_draws = records(native_text, NATIVE_DRAW_PREFIX)
    draw = draws[0] if len(draws) == 1 else {}

    sentinels = set(stage.get("enabled_sentinels", []))
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1004"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_raster_candidates_expected_pass") == 2
        and stage.get("cloud_raster_candidates_one_shot") is True
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1003-cloud-contract.enabled" in sentinels
        and "wp1004-cloud-raster-candidates.enabled" in sentinels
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
        and len(draws) == 1
        and integer(draw, "submitted") == 1
        and integer(draw, "triangles") == 112
    )
    checks["resolved_back_cull_ccw_front"] = (
        integer(draw, "cull_mode") == 2
        and integer(draw, "front_winding") == 0
    )
    checks["all_visible_triangles_window_clockwise"] = (
        integer(draw, "visible_triangles") == 21
        and integer(draw, "window_cw") == 21
        and integer(draw, "window_ccw") == 0
        and integer(draw, "degenerate") == 0
        and float(draw["area_min"]) < 0.0
        and float(draw["area_max"]) < 0.0
        and math.isfinite(float(draw["area_min"]))
        and math.isfinite(float(draw["area_max"]))
    )
    checks["all_visible_triangles_back_facing_and_culled"] = (
        integer(draw, "front_facing") == 0
        and integer(draw, "back_facing") == 21
        and integer(draw, "culled") == 21
        and integer(draw, "raster_candidates") == 0
    )
    checks["visible_triangles_have_alpha_support"] = (
        integer(draw, "visible_alpha_triangles") == 21
        and integer(draw, "raster_alpha_candidates") == 0
        and math.isclose(float(draw["visible_alpha_min"]), 0.0)
        and math.isclose(float(draw["visible_alpha_max"]), 1.0)
    )
    checks["cloud_reaches_post_backend_boundary"] = (
        len(native_draws) == 2
        and [integer(record, "sky_pass") for record in native_draws] == [0, 2]
        and all(integer(record, "submitted") == 1 for record in native_draws)
        and integer(native_draws[1], "vertices") == 65
        and integer(native_draws[1], "indices") == 336
    )
    sink = SINK_SOURCE.read_text(encoding="utf-8")
    backend = BACKEND_SOURCE.read_text(encoding="utf-8")
    checks["static_rs_x_window_cull_rule_mirrored"] = all(
        marker in sink
        for marker in (
            "windowSignedArea = -0.5f * ndcSignedAreaTwice;",
            "packet.frontWinding",
            "Renderer::CullMode::FrontAndBack",
            "Renderer::CullMode::Front",
            "Renderer::CullMode::Back",
            "traceWp1004CloudRasterCandidates(",
        )
    ) and all(
        marker in backend
        for marker in (
            "static_cast<float>(viewport.height) * -0.5f",
            "rsxSetFrontFace",
            "GCM_FRONTFACE_CW",
            "GCM_FRONTFACE_CCW",
            "GCM_CULL_FRONT",
            "GCM_CULL_BACK",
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
        "work_package": "WP-1004",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": (
            "all_clip_surviving_cloud_triangles_back_culled_"
            "zero_raster_candidates"
        ),
        "evidence": str(evidence_dir),
        "raster_contract": {
            "cull_mode": "back",
            "front_winding": "counter_clockwise",
            "visible_triangles": integer(draw, "visible_triangles"),
            "window_clockwise": integer(draw, "window_cw"),
            "window_counter_clockwise": integer(draw, "window_ccw"),
            "front_facing": integer(draw, "front_facing"),
            "back_facing": integer(draw, "back_facing"),
            "culled": integer(draw, "culled"),
            "raster_candidates": integer(draw, "raster_candidates"),
            "visible_alpha_triangles": integer(draw, "visible_alpha_triangles"),
            "raster_alpha_candidates": integer(draw, "raster_alpha_candidates"),
            "window_signed_area_min": float(draw["area_min"]),
            "window_signed_area_max": float(draw["area_max"]),
        },
        "cause": (
            "negative_y_rsx_viewport_flips_ccw_cloud_triangles_to_window_cw_"
            "while_front_face_is_forwarded_without_compensation"
        ),
        "next_test": "same_eboot_cloud_front_winding_compensation_ab",
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": sha256_file(frame_path),
        "tty_sha256": sha256_file(tty_path),
        "raster_trace_sha256": sha256_file(raster_path),
        "contract_trace_sha256": sha256_file(contract_path),
        "native_trace_sha256": sha256_file(native_path),
        "production_behavior_changed": False,
        "cloud_pixels_claimed": False,
        "correct_sky_rendering_claimed": False,
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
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
