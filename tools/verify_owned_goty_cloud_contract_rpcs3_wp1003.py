#!/usr/bin/env python3
"""Verify the WP1003 submitted cloud texture, alpha, UV, and clip contract."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "02b6582f6edff70599604bade59cd53fd73ead4e054e75518c340dcda865037e"
EXPECTED_LINKED_ELF_SHA256 = "aaf5f2b1225f23fe51563df462ed4eca0f603ff3caa32c59949bd70fe0dc01df"
CONFIG_PREFIX = "OPENMW_PS3_WP1003_CLOUD_CONTRACT "
DRAW_PREFIX = "OPENMW_PS3_WP1003_CLOUD_DRAW "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
SINK_SOURCE = ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"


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


def vector(record: dict[str, str], key: str) -> tuple[float, ...]:
    return tuple(float(component) for component in record[key].split(","))


def finite_vector(record: dict[str, str], key: str, size: int) -> bool:
    value = vector(record, key)
    return len(value) == size and all(math.isfinite(component) for component in value)


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-door-transition-frame.ppm"
    contract_path = evidence_dir / "cloud-contract.txt"
    native_path = evidence_dir / "sky-native-submission.txt"
    for path in (
        result_path,
        tty_path,
        frame_path,
        contract_path,
        native_path,
        SINK_SOURCE,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    contract_text = contract_path.read_text(encoding="utf-8")
    native_text = native_path.read_text(encoding="utf-8")
    configs = records(tty, CONFIG_PREFIX)
    draws = records(contract_text, DRAW_PREFIX)
    native_draws = records(native_text, NATIVE_DRAW_PREFIX)
    draw = draws[0] if len(draws) == 1 else {}

    checks: dict[str, bool] = {}
    sentinels = set(stage.get("enabled_sentinels", []))
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1003"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_contract_expected_pass") == 2
        and stage.get("cloud_contract_one_shot") is True
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1000-sky-native.enabled" in sentinels
        and "wp1003-cloud-contract.enabled" in sentinels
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
        and integer(draw, "vertices") == 65
        and integer(draw, "triangles") == 112
    )
    checks["source_texture_has_alpha"] = (
        integer(draw, "texture_encoding") == 1
        and integer(draw, "texture_width") == 512
        and integer(draw, "texture_height") == 512
        and integer(draw, "texture_bytes") == 1048576
        and integer(draw, "alpha_valid") == 1
        and integer(draw, "alpha_min") == 0
        and integer(draw, "alpha_max") == 255
        and integer(draw, "alpha_sum") == 16880397
        and integer(draw, "alpha_zero") == 31347
        and integer(draw, "alpha_nonzero") == 230797
        and integer(draw, "alpha_opaque") == 27
        and tuple(int(value) for value in draw["alpha_bins"].split(","))
        == (31347, 103604, 103585, 21056, 2525, 27)
    )
    checks["vertex_alpha_has_signal"] = (
        math.isclose(float(draw["color_alpha_min"]), 0.0)
        and math.isclose(float(draw["color_alpha_max"]), 1.0)
        and integer(draw, "color_alpha_nonzero") == 49
    )
    checks["finite_non_degenerate_uv_contract"] = (
        finite_vector(draw, "uv_min", 2)
        and finite_vector(draw, "uv_max", 2)
        and finite_vector(draw, "transformed_uv_min", 2)
        and finite_vector(draw, "transformed_uv_max", 2)
        and vector(draw, "uv_min")[0] < vector(draw, "uv_max")[0]
        and vector(draw, "uv_min")[1] < vector(draw, "uv_max")[1]
        and vector(draw, "transformed_uv_min")[0]
        < vector(draw, "transformed_uv_max")[0]
        and vector(draw, "transformed_uv_min")[1]
        < vector(draw, "transformed_uv_max")[1]
    )
    checks["visible_clip_coverage"] = (
        integer(draw, "clip_finite") == 65
        and integer(draw, "clip_positive_w") == 32
        and integer(draw, "clip_inside") == 8
        and integer(draw, "visible_triangles") == 21
        and finite_vector(draw, "ndc_min", 3)
        and finite_vector(draw, "ndc_max", 3)
        and finite_vector(draw, "clipped_ndc_min", 2)
        and finite_vector(draw, "clipped_ndc_max", 2)
        and vector(draw, "clipped_ndc_min")[0] <= -1.0
        and vector(draw, "clipped_ndc_max")[0] >= 1.0
        and vector(draw, "clipped_ndc_max")[1] >= 1.0
    )
    checks["cloud_reaches_post_backend_boundary"] = (
        len(native_draws) == 2
        and [integer(record, "sky_pass") for record in native_draws] == [0, 2]
        and all(integer(record, "submitted") == 1 for record in native_draws)
        and integer(native_draws[1], "vertices") == 65
        and integer(native_draws[1], "indices") == 336
        and integer(native_draws[1], "texture_width") == 512
        and integer(native_draws[1], "texture_height") == 512
    )
    source = SINK_SOURCE.read_text(encoding="utf-8")
    submit_position = source.find("if (!mBackend.submit(packet))")
    trace_position = source.find("traceWp1003CloudContract(", submit_position)
    checks["static_release_disabled_post_submit_boundary"] = (
        "Wp1003CloudContractSentinelPath" in source
        and "Wp1003CloudContractTracePath" in source
        and "static bool traced = false;" in source
        and "packet.program != ShaderPack::ProgramId::Sky" in source
        and "packet.skyPass != 2" in source
        and submit_position >= 0
        and trace_position > submit_position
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
        "work_package": "WP-1003",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": (
            "submitted_cloud_has_texture_vertex_uv_and_clip_signal_"
            "raster_compositing_boundary_remains"
        ),
        "evidence": str(evidence_dir),
        "cloud_contract": {
            "texture_alpha_nonzero": integer(draw, "alpha_nonzero"),
            "texture_alpha_zero": integer(draw, "alpha_zero"),
            "vertex_alpha_nonzero": integer(draw, "color_alpha_nonzero"),
            "clip_positive_w_vertices": integer(draw, "clip_positive_w"),
            "clip_inside_vertices": integer(draw, "clip_inside"),
            "visible_triangles": integer(draw, "visible_triangles"),
            "triangles": integer(draw, "triangles"),
            "uv_min": vector(draw, "uv_min"),
            "uv_max": vector(draw, "uv_max"),
            "transformed_uv_min": vector(draw, "transformed_uv_min"),
            "transformed_uv_max": vector(draw, "transformed_uv_max"),
            "ndc_min": vector(draw, "ndc_min"),
            "ndc_max": vector(draw, "ndc_max"),
            "clipped_ndc_min": vector(draw, "clipped_ndc_min"),
            "clipped_ndc_max": vector(draw, "clipped_ndc_max"),
        },
        "ruled_out": [
            "fully_transparent_source_texture",
            "all_zero_vertex_alpha",
            "non_finite_or_degenerate_uv_range",
            "complete_clip_rejection",
            "cloud_draw_rejected_before_backend_success",
        ],
        "remaining_boundary": "raster_acceptance_depth_cull_sampling_or_blend_output",
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": sha256_file(frame_path),
        "tty_sha256": sha256_file(tty_path),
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
