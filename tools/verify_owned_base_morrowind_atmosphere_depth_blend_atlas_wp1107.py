#!/usr/bin/env python3
"""Verify the WP1107 pass-0 atmosphere depth/blend atlas."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp1107-base-morrowind-atmosphere-depth-blend-atlas-rpcs3-0001"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1107-owned-base-morrowind-atmosphere-depth-blend-atlas-rpcs3-v1"
EBOOT_SHA256 = "7a2bb6a877f067add14f49d897a2ee887ec5aae448612c1148747dff47ad94c4"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_record(path: Path) -> dict[str, str]:
    prefix = "OPENMW_PS3_WP1107_ATMOSPHERE_DEPTH_BLEND_ATLAS_RESULT "
    matches = [line for line in path.read_text(encoding="utf-8").splitlines()
               if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one WP1107 result in {path}")
    return dict(token.split("=", 1) for token in matches[0].split()[1:] if "=" in token)


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    parts = path.read_bytes().split(b"\n", 3)
    if len(parts) != 4 or parts[0] != b"P6" or parts[2] != b"255":
        raise ValueError(f"unsupported PPM: {path}")
    width, height = (int(value) for value in parts[1].split())
    if len(parts[3]) != width * height * 3:
        raise ValueError(f"PPM payload length drifted: {path}")
    return width, height, parts[3]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = args.evidence.resolve(strict=True)
    stage_root = args.stage.resolve(strict=True)
    output = args.output or evidence / "atmosphere-depth-blend-atlas-verification.json"
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    result = json.loads((evidence / "result.json").read_text(encoding="utf-8-sig"))
    record = parse_record(evidence / "guest-wp1107-atmosphere-depth-blend-atlas.txt")
    control_path = evidence / "guest-wp1107-atmosphere-depth-blend-control.ppm"
    atlas_path = evidence / "guest-wp1107-atmosphere-depth-blend-atlas.ppm"
    width, height, control = read_ppm(control_path)
    atlas_width, atlas_height, atlas = read_ppm(atlas_path)
    bands = {
        "lequal_blend_on": (0, 320),
        "lequal_blend_off": (320, 640),
        "depth_off_blend_on": (640, 960),
        "depth_off_blend_off": (960, 1280),
    }
    band_changes = {}
    for name, (left, right) in bands.items():
        changed = 0
        for y in range(height):
            row = y * width * 3
            for x in range(left, right):
                offset = row + x * 3
                changed += control[offset:offset + 3] != atlas[offset:offset + 3]
        band_changes[name] = changed
    changed_pixels = sum(band_changes.values())
    changed_rgb_bytes = sum(first != second for first, second in zip(control, atlas))
    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1107"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1107_eboot_sha256") == EBOOT_SHA256
            and stage.get("same_packet_condition_draws") == 4
            and stage.get("atlas_front_winding") == "clockwise"
            and stage.get("production_repair_enabled") is False
        ),
        "runner_contract": (
            result.get("passed") is True and result.get("timed_out") is False
            and result.get("wp1061_gate_passed") is True
            and result.get("wp1107_atmosphere_depth_blend_gate_passed") is True
            and result.get("wp1107_atmosphere_panorama_gate_passed") is True
            and result.get("fatal_lines") == 0 and result.get("cell_enomem_lines") == 0
        ),
        "atlas_contract": (
            record.get("same_packet") == "1" and record.get("sky_pass") == "0"
            and record.get("passive_control") == "1"
            and record.get("condition_draws") == "4"
            and record.get("source_front_winding") == "0"
            and record.get("atlas_front_winding") == "1"
            and record.get("restored_front_winding") == "0"
            and record.get("cull_mode") == "2"
            and record.get("cloud_pass_affected") == "0"
        ),
        "captures_are_exact": (
            record.get("control_captured") == "1" and record.get("atlas_captured") == "1"
            and (width, height) == (1280, 720)
            and (atlas_width, atlas_height) == (1280, 720)
        ),
        "all_conditions_are_framebuffer_noops": (
            record.get("control_hash") == record.get("atlas_hash")
            and sha256_file(control_path) == sha256_file(atlas_path)
            and changed_pixels == 0 and changed_rgb_bytes == 0
            and all(value == 0 for value in band_changes.values())
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1107",
        "passed": all(checks.values()),
        "classification": "front_eligible_atmosphere_noop_with_depth_and_blend_disabled",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "record": record,
        "framebuffer": {
            "width": width, "height": height,
            "changed_pixels": changed_pixels,
            "changed_rgb_bytes": changed_rgb_bytes,
            "condition_changed_pixels": band_changes,
            "control_sha256": sha256_file(control_path),
            "atlas_sha256": sha256_file(atlas_path),
        },
        "ordinary_depth_rejection_is_sufficient_explanation": False,
        "alpha_blend_is_sufficient_explanation": False,
        "physical_ps3_evidence": False,
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"WP1107_VERIFY passed={int(report['passed'])} checks={report['checks_passed']}/{report['checks_total']} changed_pixels={changed_pixels}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
