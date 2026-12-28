#!/usr/bin/env python3
"""Verify the corrected WP1106 atmosphere front-face A/B."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / (
    "reports/runtime/wp1106-base-morrowind-atmosphere-front-face-ab-rpcs3-0002"
)
DEFAULT_STAGE = ROOT / (
    "artifacts/diagnostics/wp1106-owned-base-morrowind-atmosphere-front-face-ab-rpcs3-v2"
)
WP1105_VERIFICATION = ROOT / (
    "reports/runtime/wp1105-base-morrowind-atmosphere-raster-passive-rpcs3-0003/atmosphere-raster-passive-verification.json"
)
EBOOT_SHA256 = "e82ee4a6f5fcfec8d43f2173ed1ac7af40ced5fe0c6478b810e8b83463a2a415"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_record(path: Path, prefix: str) -> dict[str, str]:
    matches = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith(prefix)
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one {prefix!r} record in {path}")
    return dict(token.split("=", 1) for token in matches[0].split()[1:] if "=" in token)


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    parts = path.read_bytes().split(b"\n", 3)
    if len(parts) != 4 or parts[0] != b"P6" or parts[2] != b"255":
        raise ValueError(f"unsupported PPM: {path}")
    width, height = (int(value) for value in parts[1].split())
    pixels = parts[3]
    if len(pixels) != width * height * 3:
        raise ValueError(f"PPM payload length drifted: {path}")
    return width, height, pixels


def integer(record: dict[str, str], name: str) -> int:
    return int(record[name], 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    evidence = args.evidence.resolve(strict=True)
    stage_root = args.stage.resolve(strict=True)
    output = args.output or evidence / "atmosphere-front-face-ab-verification.json"
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    result = json.loads((evidence / "result.json").read_text(encoding="utf-8-sig"))
    prior = json.loads(WP1105_VERIFICATION.read_text(encoding="utf-8"))
    record = parse_record(
        evidence / "guest-wp1106-atmosphere-front-face-ab.txt",
        "OPENMW_PS3_WP1106_ATMOSPHERE_FRONT_FACE_AB_RESULT ",
    )
    control_path = evidence / "guest-wp1106-atmosphere-front-face-control.ppm"
    variant_path = evidence / "guest-wp1106-atmosphere-front-face-clockwise.ppm"
    control_width, control_height, control_pixels = read_ppm(control_path)
    variant_width, variant_height, variant_pixels = read_ppm(variant_path)
    changed_pixels = sum(
        control_pixels[offset : offset + 3] != variant_pixels[offset : offset + 3]
        for offset in range(0, len(control_pixels), 3)
    )
    changed_rgb_bytes = sum(
        first != second for first, second in zip(control_pixels, variant_pixels)
    )

    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1106"
            and stage.get("source_stage_work_package") == "WP-1103"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1106_eboot_sha256") == EBOOT_SHA256
            and stage.get("atmosphere_front_face_ab_enabled") is True
            and stage.get("late_depth_reassert_before_each_draw") is True
            and stage.get("production_repair_enabled") is False
        ),
        "runner_contract": (
            result.get("passed") is True
            and result.get("timed_out") is False
            and result.get("wp1061_gate_passed") is True
            and result.get("wp1106_atmosphere_front_face_gate_passed") is True
            and result.get("wp1106_atmosphere_panorama_gate_passed") is True
            and result.get("fatal_lines") == 0
            and result.get("cell_enomem_lines") == 0
        ),
        "same_submit_front_only_contract": (
            integer(record, "same_packet") == 1
            and integer(record, "panorama_ready") == 1
            and integer(record, "sky_pass") == 0
            and integer(record, "ordinary_control_draw") == 1
            and integer(record, "variant_duplicate_draw") == 1
            and integer(record, "clear") == 0
            and record.get("changed_state") == "front_winding_only"
            and integer(record, "late_depth_reassert_before_each_draw") == 1
            and integer(record, "source_front_winding") == 0
            and integer(record, "variant_front_winding") == 1
            and integer(record, "restored_front_winding") == 0
            and integer(record, "cloud_pass_affected") == 0
        ),
        "production_depth_blend_contract": (
            integer(record, "depth_enabled") == 1
            and record.get("depth_func") == "lequal"
            and record.get("depth_write") == "disabled"
            and record.get("blend") == "source_alpha_one_minus_source_alpha"
            and record.get("surface_format") == "x8r8g8b8"
        ),
        "captures_are_exact": (
            integer(record, "control_captured") == 1
            and integer(record, "variant_captured") == 1
            and (control_width, control_height) == (1280, 720)
            and (variant_width, variant_height) == (1280, 720)
        ),
        "clockwise_front_is_still_framebuffer_noop": (
            record.get("control_hash") == record.get("variant_hash")
            and sha256_file(control_path) == sha256_file(variant_path)
            and changed_pixels == 0
            and changed_rgb_bytes == 0
        ),
        "prior_cull_classification_is_exact": (
            prior.get("passed") is True
            and prior.get("classification")
            == "atmosphere_pass0_is_fully_back_culled_at_panorama"
            and prior["raster"].get("visible_triangles") == "10"
            and prior["raster"].get("raster_candidates") == "0"
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1106",
        "passed": all(checks.values()),
        "classification": "clockwise_front_with_production_depth_order_still_framebuffer_noop",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "evidence": str(evidence),
        "stage": str(stage_root),
        "eboot_sha256": EBOOT_SHA256,
        "record": record,
        "framebuffer": {
            "width": control_width,
            "height": control_height,
            "changed_pixels": changed_pixels,
            "changed_rgb_bytes": changed_rgb_bytes,
            "control_sha256": sha256_file(control_path),
            "clockwise_sha256": sha256_file(variant_path),
        },
        "front_winding_only_is_sufficient": False,
        "physical_ps3_evidence": False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1106_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"changed_pixels={changed_pixels}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
