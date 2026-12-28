#!/usr/bin/env python3
"""Verify the WP1108 pass-0 atmosphere cull/shader atlas."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp1108-base-morrowind-atmosphere-cull-shader-atlas-rpcs3-0001"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1108-owned-base-morrowind-atmosphere-cull-shader-atlas-rpcs3-v1"
DEFAULT_PRIOR = ROOT / "reports/renderer/wp1107-atmosphere-depth-blend-atlas.json"
EBOOT_SHA256 = "14afdccc0344cfcf1f94e56448851c95717f37807a20102fa66fd0996abe48a5"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_record(path: Path) -> dict[str, str]:
    prefix = "OPENMW_PS3_WP1108_ATMOSPHERE_CULL_SHADER_ATLAS_RESULT "
    matches = [line for line in path.read_text(encoding="utf-8").splitlines()
               if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one WP1108 result in {path}")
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
    parser.add_argument("--prior", type=Path, default=DEFAULT_PRIOR)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = args.evidence.resolve(strict=True)
    stage_root = args.stage.resolve(strict=True)
    prior_path = args.prior.resolve(strict=True)
    output = args.output or evidence / "atmosphere-cull-shader-atlas-verification.json"
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    result = json.loads((evidence / "result.json").read_text(encoding="utf-8-sig"))
    prior = json.loads(prior_path.read_text(encoding="utf-8"))
    record = parse_record(evidence / "guest-wp1108-atmosphere-cull-shader-atlas.txt")
    control_path = evidence / "guest-wp1108-atmosphere-cull-shader-control.ppm"
    atlas_path = evidence / "guest-wp1108-atmosphere-cull-shader-atlas.ppm"
    width, height, control = read_ppm(control_path)
    atlas_width, atlas_height, atlas = read_ppm(atlas_path)
    bands = {
        "production_lequal": (0, 320),
        "constant_lequal": (320, 640),
        "production_depth_off": (640, 960),
        "constant_depth_off": (960, 1280),
    }
    band_changes: dict[str, int] = {}
    band_colors: dict[str, list[dict[str, object]]] = {}
    for name, (left, right) in bands.items():
        colors: Counter[tuple[int, int, int]] = Counter()
        for y in range(height):
            row = y * width * 3
            for x in range(left, right):
                offset = row + x * 3
                before = control[offset:offset + 3]
                after = atlas[offset:offset + 3]
                if before != after:
                    colors[tuple(after)] += 1
        band_changes[name] = sum(colors.values())
        band_colors[name] = [
            {"rgb": list(rgb), "pixels": count}
            for rgb, count in colors.most_common()
        ]
    changed_pixels = sum(band_changes.values())
    changed_rgb_bytes = sum(first != second for first, second in zip(control, atlas))
    production_color = [117, 160, 215]
    constant_color = [255, 0, 255]
    expected_changes = {
        "production_lequal": 100406,
        "constant_lequal": 102160,
        "production_depth_off": 102119,
        "constant_depth_off": 100472,
    }
    expected_colors = {
        "production_lequal": [{"rgb": production_color, "pixels": 100406}],
        "constant_lequal": [{"rgb": constant_color, "pixels": 102160}],
        "production_depth_off": [{"rgb": production_color, "pixels": 102119}],
        "constant_depth_off": [{"rgb": constant_color, "pixels": 100472}],
    }
    prior_conditions = prior.get("atlas", {}).get("conditions", {})
    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1108"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1108_eboot_sha256") == EBOOT_SHA256
            and stage.get("same_packet_condition_draws") == 4
            and stage.get("cull_disabled_for_atlas") is True
            and stage.get("production_and_constant_fragment_compared") is True
            and stage.get("production_repair_enabled") is False
        ),
        "runner_contract": (
            result.get("passed") is True and result.get("timed_out") is False
            and result.get("wp1061_gate_passed") is True
            and result.get("wp1108_atmosphere_cull_shader_gate_passed") is True
            and result.get("wp1108_atmosphere_panorama_gate_passed") is True
            and result.get("fatal_lines") == 0 and result.get("cell_enomem_lines") == 0
        ),
        "atlas_contract": (
            record.get("same_packet") == "1" and record.get("panorama_ready") == "1"
            and record.get("sky_pass") == "0" and record.get("passive_control") == "1"
            and record.get("condition_draws") == "4" and record.get("clear") == "0"
            and record.get("cull") == "none" and record.get("blend") == "disabled"
            and record.get("depth_write") == "disabled"
            and record.get("source_state_restored") == "1"
            and record.get("cloud_pass_affected") == "0"
            and record.get("bands") == (
                "production_lequal:0:320,constant_lequal:320:320,"
                "production_depth_off:640:320,constant_depth_off:960:320")
        ),
        "captures_are_exact": (
            record.get("control_captured") == "1" and record.get("atlas_captured") == "1"
            and (width, height) == (1280, 720)
            and (atlas_width, atlas_height) == (1280, 720)
        ),
        "four_conditions_render_expected_output": (
            band_changes == expected_changes and band_colors == expected_colors
            and changed_pixels == 405157 and changed_rgb_bytes == 1215471
        ),
        "cull_disable_enables_output_with_blend_disabled": (
            prior.get("passed") is True
            and set(prior_conditions.values()) == {0}
            and band_changes["production_lequal"] > 0
            and band_changes["production_depth_off"] > 0
            and band_colors["production_lequal"][0]["rgb"] == production_color
            and band_colors["production_depth_off"][0]["rgb"] == production_color
            and band_colors["constant_lequal"][0]["rgb"] == constant_color
            and band_colors["constant_depth_off"][0]["rgb"] == constant_color
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1108",
        "passed": all(checks.values()),
        "classification": "pass0_output_with_cull_and_blend_disabled",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "record": record,
        "framebuffer": {
            "width": width,
            "height": height,
            "changed_pixels": changed_pixels,
            "changed_rgb_bytes": changed_rgb_bytes,
            "condition_changed_pixels": band_changes,
            "condition_output_colors": band_colors,
            "control_sha256": sha256_file(control_path),
            "atlas_sha256": sha256_file(atlas_path),
        },
        "prior_wp1107_condition_changed_pixels": prior_conditions,
        "cull_disable_is_required_for_observed_atlas_output": True,
        "culling_is_sufficient_complete_repair": False,
        "production_fragment_path_functional_with_blend_disabled": True,
        "lequal_depth_path_functional_with_blend_disabled": True,
        "production_repair_implemented": False,
        "physical_ps3_evidence": False,
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1108_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"changed_pixels={changed_pixels}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
