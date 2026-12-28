#!/usr/bin/env python3
"""Verify the exact WP970 two-texture terrain-blend RPCS3 path."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp970-terrain-blend-native-rpcs3-0001"
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/wp970-owned-goty-terrain-blend-native-rpcs3-v1"
    / "result.json"
)
EXPECTED_PROGRAM_SHA256 = (
    "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8"
)
EXPECTED_EBOOT_SHA256 = (
    "9749fff576630f46dfba30b4405ad44c4e42578d5d1ee0254f55353051355b19"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "48129084d3e6881ccb68132758d8ebf34c864a294c1bf8a0cdb08ed7865b79fb"
)


def marker_fields(text: str, marker: str) -> dict[str, str]:
    match = re.search(rf"(?m)^{re.escape(marker)} (?P<fields>.+)\r?$", text)
    if match is None:
        return {}
    return dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", match.group("fields")))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    tty = (args.evidence / "TTY.log").read_text(encoding="utf-8", errors="replace")
    result = json.loads((args.evidence / "result.json").read_text(encoding="utf-8"))
    frame = json.loads(
        (args.evidence / "door-transition-frame-verification.json").read_text(
            encoding="utf-8"
        )
    )
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    image_path = args.evidence / "guest-door-transition-frame.ppm"
    image_sha256 = hashlib.sha256(image_path.read_bytes()).hexdigest()

    config = marker_fields(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_NATIVE_CONFIG")
    resource = marker_fields(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE")
    native = marker_fields(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_NATIVE")
    census = marker_fields(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS")

    expected_resource = {
        "schema": "1",
        "leaves": "33",
        "bridge_rejected": "17",
        "emitted": "16",
        "program": "terrain_blend",
        "program_sha": EXPECTED_PROGRAM_SHA256,
        "active_units": "0x0000000000000003",
        "diffuse_unit": "0",
        "blendmap_unit": "1",
        "blend_mode": "additive",
        "src": "src_alpha",
        "dst": "one",
        "depth": "equal",
        "resource_visited": "15",
        "resource_submitted": "15",
        "base_submitted": "16",
        "last_resource": "0",
    }
    checks = {
        "config_exact": config
        == {
            "schema": "1",
            "enabled": "1",
            "selected_layer": "1",
            "diffuse_unit": "0",
            "blendmap_unit": "1",
            "src": "src_alpha",
            "dst": "one",
            "depth": "equal",
            "other_blend_layers_unchanged": "1",
        },
        "resource_contract_exact": resource == expected_resource,
        "native_contract_exact": native
        == {
            "schema": "1",
            "program": "terrain_blend",
            "diffuse_unit": "0",
            "blendmap_unit": "1",
            "src": "src_alpha",
            "dst": "one",
            "depth": "equal",
            "shadows": "0",
            "radial_fog": "0",
            "exponential_fog": "0",
        },
        "other_permutations_fail_closed": (
            int(resource.get("bridge_rejected", "-1")) == 17
            and int(resource.get("emitted", "-1"))
            - int(resource.get("resource_visited", "-1"))
            == 1
            and census.get("terrain_blend_last") == "20"
        ),
        "accepted_blends_reached_rsx": (
            resource.get("resource_visited") == "15"
            and resource.get("resource_submitted") == "15"
            and census.get("terrain_blend_resource_visited") == "15"
            and census.get("terrain_blend_submitted") == "15"
        ),
        "base_still_submitted": census.get("terrain_base_submitted") == "16",
        "ordinary_door_route_passed": (
            bool(result.get("wp961_gate_passed"))
            and result.get("wp961_destination_grid_x") == 16
            and result.get("wp961_destination_grid_y") == 4
            and result.get("wp961_post_transition_frame_world_draws", 0) >= 18
        ),
        "no_runtime_failure": (
            result.get("fatal_lines") == 0
            and result.get("cell_enomem_lines") == 0
            and "std::bad_alloc" not in tty
            and "OPENMW_PS3_FATAL" not in tty
        ),
        "stage_exact": (
            stage.get("work_package") == "WP-970"
            and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
            and stage.get("payload_manifest_sha256")
            == EXPECTED_PAYLOAD_MANIFEST_SHA256
            and bool(stage.get("terrain_blend_native_diagnostic"))
            and bool(stage.get("terrain_blend_selected_submission_enabled"))
            and stage.get("terrain_blend_selected_blendmap_unit") == 1
            and not bool(stage.get("terrain_blend_contract_diagnostic"))
            and not bool(stage.get("physical_ps3_evidence"))
        ),
        "frame_valid": (
            bool(frame.get("passed"))
            and frame.get("width") == 1280
            and frame.get("height") == 720
            and frame.get("sha256") == image_sha256
            and frame.get("world_region_nonblack_pixels", 0) > 0
        ),
    }
    verification = {
        "schema_version": 1,
        "work_package": "WP-970",
        "passed": all(checks.values()),
        "checks": checks,
        "terrain_blend_resource": resource,
        "terrain_blend_native": native,
        "program_sha256": EXPECTED_PROGRAM_SHA256,
        "blend_contract": {
            "diffuse_texture_unit": 0,
            "blendmap_texture_unit": 1,
            "source": "src_alpha",
            "destination": "one",
            "depth": "equal",
            "accepted_resource_visits": 15,
            "accepted_rsx_submissions": 15,
            "bridge_rejections": 17,
            "finite_mapper_rejections": 1,
        },
        "frame": {
            "width": frame.get("width"),
            "height": frame.get("height"),
            "sha256": image_sha256,
            "world_region_nonblack_pixels": frame.get(
                "world_region_nonblack_pixels"
            ),
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (args.evidence / "terrain-blend-native-verification.json")
    output.write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
