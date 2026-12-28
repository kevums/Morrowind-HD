#!/usr/bin/env python3
"""Verify the WP1105 panorama-armed atmosphere raster/passive capture."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / (
    "reports/runtime/wp1105-base-morrowind-atmosphere-raster-passive-rpcs3-0003"
)
DEFAULT_STAGE = ROOT / (
    "artifacts/diagnostics/wp1105-owned-base-morrowind-atmosphere-raster-passive-rpcs3-v1"
)
EBOOT_SHA256 = "842bfedae333945557b6983b28921854c5946208ede427e66c5d51cff2024928"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_record(path: Path, prefix: str) -> dict[str, str]:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line]
    matches = [line for line in lines if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one {prefix!r} record in {path}, found {len(matches)}")
    result: dict[str, str] = {}
    for token in matches[0].split()[1:]:
        if "=" in token:
            key, value = token.split("=", 1)
            result[key] = value
    return result


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    payload = path.read_bytes()
    parts = payload.split(b"\n", 3)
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
    output = args.output or evidence / "atmosphere-raster-passive-verification.json"
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    result = json.loads((evidence / "result.json").read_text(encoding="utf-8"))
    raster = parse_record(
        evidence / "guest-wp1105-atmosphere-raster-candidates.txt",
        "OPENMW_PS3_WP1105_ATMOSPHERE_RASTER_DRAW ",
    )
    passive = parse_record(
        evidence / "guest-wp1105-atmosphere-passive-contribution.txt",
        "OPENMW_PS3_WP1105_ATMOSPHERE_PASSIVE_RESULT ",
    )
    pre_path = evidence / "guest-wp1105-atmosphere-passive-pre.ppm"
    post_path = evidence / "guest-wp1105-atmosphere-passive-post.ppm"
    pre_width, pre_height, pre_pixels = read_ppm(pre_path)
    post_width, post_height, post_pixels = read_ppm(post_path)
    changed_pixels = sum(
        pre_pixels[offset : offset + 3] != post_pixels[offset : offset + 3]
        for offset in range(0, len(pre_pixels), 3)
    )
    changed_rgb_bytes = sum(first != second for first, second in zip(pre_pixels, post_pixels))

    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1105"
            and stage.get("source_stage_work_package") == "WP-1103"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1105_eboot_sha256") == EBOOT_SHA256
            and stage.get("atmosphere_raster_candidates_enabled") is True
            and stage.get("atmosphere_passive_contribution_enabled") is True
            and stage.get("panorama_camera_armed") is True
            and stage.get("render_state_changed") is False
            and stage.get("duplicate_draw") is False
        ),
        "runner_contract": (
            result.get("passed") is True
            and result.get("wp1061_gate_passed") is True
            and result.get("wp1105_atmosphere_capture_gate_passed") is True
            and result.get("wp1105_atmosphere_panorama_gate_passed") is True
            and result.get("fatal_lines") == 0
            and result.get("cell_enomem_lines") == 0
        ),
        "ordinary_atmosphere_state": (
            integer(passive, "ordinary_production_draw") == 1
            and integer(passive, "panorama_ready") == 1
            and integer(passive, "render_state_changed") == 0
            and integer(passive, "duplicate_draw") == 0
            and integer(passive, "clear") == 0
            and integer(passive, "sky_pass") == 0
            and integer(passive, "depth_enabled") == 1
            and passive.get("depth_func") == "lequal"
            and passive.get("depth_write") == "disabled"
            and integer(passive, "cull_mode") == 2
            and integer(passive, "front_winding") == 0
            and passive.get("fragment_program") == "sky"
            and passive.get("surface_format") == "x8r8g8b8"
        ),
        "negative_y_cull_classification": (
            integer(raster, "submitted") == 1
            and integer(raster, "sky_pass") == 0
            and integer(raster, "triangles") == 46
            and integer(raster, "visible_triangles") == 10
            and integer(raster, "window_cw") == 10
            and integer(raster, "window_ccw") == 0
            and integer(raster, "front_facing") == 0
            and integer(raster, "back_facing") == 10
            and integer(raster, "culled") == 10
            and integer(raster, "raster_candidates") == 0
            and integer(raster, "visible_alpha_triangles") == 10
            and integer(raster, "raster_alpha_candidates") == 0
        ),
        "passive_images_captured": (
            integer(passive, "pre_captured") == 1
            and integer(passive, "post_captured") == 1
            and (pre_width, pre_height) == (1280, 720)
            and (post_width, post_height) == (1280, 720)
        ),
        "ordinary_draw_is_framebuffer_noop": (
            passive.get("pre_hash") == passive.get("post_hash")
            and sha256_file(pre_path) == sha256_file(post_path)
            and changed_pixels == 0
            and changed_rgb_bytes == 0
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1105",
        "passed": all(checks.values()),
        "classification": "atmosphere_pass0_is_fully_back_culled_at_panorama",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "evidence": str(evidence),
        "stage": str(stage_root),
        "eboot_sha256": EBOOT_SHA256,
        "raster": {key: value for key, value in raster.items()},
        "passive": {key: value for key, value in passive.items()},
        "framebuffer": {
            "width": pre_width,
            "height": pre_height,
            "changed_pixels": changed_pixels,
            "changed_rgb_bytes": changed_rgb_bytes,
            "pre_sha256": sha256_file(pre_path),
            "post_sha256": sha256_file(post_path),
        },
        "physical_ps3_evidence": False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1105_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"changed_pixels={changed_pixels}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
