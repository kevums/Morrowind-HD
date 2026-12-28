#!/usr/bin/env python3
"""Verify the WP1109 cull-only production atmosphere repair."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp1109-base-morrowind-atmosphere-cull-repair-rpcs3-0001"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1109-owned-base-morrowind-atmosphere-cull-repair-rpcs3-v1"
DEFAULT_WP1108 = ROOT / "reports/runtime/wp1108-base-morrowind-atmosphere-cull-shader-atlas-rpcs3-0001/atmosphere-cull-shader-atlas-verification.json"
EBOOT_SHA256 = "20cfa80fbe491736d86d76424f5bbbab1f354f39d4bb54f0443ea01b16e0b87c"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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
    parser.add_argument("--wp1108", type=Path, default=DEFAULT_WP1108)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = args.evidence.resolve(strict=True)
    stage_root = args.stage.resolve(strict=True)
    output = args.output or evidence / "atmosphere-cull-repair-verification.json"
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    result = json.loads((evidence / "result.json").read_text(encoding="utf-8-sig"))
    wp1108 = json.loads(args.wp1108.resolve(strict=True).read_text(encoding="utf-8"))
    tty = (evidence / "TTY.log").read_text(encoding="utf-8", errors="replace")
    marker_pattern = re.compile(
        r"^OPENMW_PS3_WP1109_ATMOSPHERE_CULL_REPAIR schema=1 "
        r"release_default=1 sky_pass=0 source_cull=2 applied_cull=0 "
        r"cloud_pass_affected=0$", re.MULTILINE)
    marker_count = len(marker_pattern.findall(tty))
    panorama_path = evidence / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    width, height, pixels = read_ppm(panorama_path)
    colors = Counter(map(tuple, zip(pixels[0::3], pixels[1::3], pixels[2::3])))
    blank_color = (245, 235, 224)
    sky_blue = (117, 160, 215)
    magenta = (255, 0, 255)
    prior_conditions = wp1108["framebuffer"]["condition_changed_pixels"]
    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1109"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1109_eboot_sha256") == EBOOT_SHA256
            and stage.get("atmosphere_cull_repair_release_default") is True
            and stage.get("atmosphere_pass0_source_cull_mode") == "back"
            and stage.get("atmosphere_pass0_applied_cull_mode") == "none"
            and stage.get("cloud_pass2_cull_mode_preserved") is True
            and stage.get("non_sky_cull_mode_preserved") is True
        ),
        "runner_contract": (
            result.get("passed") is True and result.get("timed_out") is False
            and result.get("wp1061_gate_passed") is True
            and result.get("wp1109_atmosphere_cull_repair_gate_passed") is True
            and result.get("wp1109_atmosphere_panorama_gate_passed") is True
            and result.get("fatal_lines") == 0 and result.get("cell_enomem_lines") == 0
        ),
        "runtime_repair_marker": marker_count == 1,
        "ordinary_panorama_capture": (
            (width, height) == (1280, 720)
            and tuple(pixels[:3]) == blank_color
            and colors[blank_color] == 48766
            and colors[sky_blue] == 0 and colors[magenta] == 0
        ),
        "blend_is_remaining_discriminator": (
            wp1108.get("passed") is True
            and prior_conditions["production_lequal"] == 100406
            and prior_conditions["production_depth_off"] == 102119
            and wp1108["framebuffer"]["condition_output_colors"]["production_lequal"][0]["rgb"] == list(sky_blue)
            and colors[sky_blue] == 0
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1109",
        "passed": all(checks.values()),
        "classification": "cull_only_production_repair_does_not_restore_atmosphere",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "runtime_repair_marker_count": marker_count,
        "panorama": {
            "width": width,
            "height": height,
            "sha256": sha256_file(panorama_path),
            "top_left_rgb": list(pixels[:3]),
            "blank_background_pixels": colors[blank_color],
            "wp1108_sky_blue_pixels": colors[sky_blue],
            "diagnostic_magenta_pixels": colors[magenta],
        },
        "wp1108_production_blend_disabled_changed_pixels": {
            "lequal": prior_conditions["production_lequal"],
            "depth_off": prior_conditions["production_depth_off"],
        },
        "cull_only_repair_accepted": False,
        "production_alpha_blend_is_remaining_discriminator": True,
        "next_candidate": "two_sided_opaque_atmosphere_pass0",
        "physical_ps3_evidence": False,
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1109_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"blank={colors[blank_color]} sky_blue={colors[sky_blue]}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
