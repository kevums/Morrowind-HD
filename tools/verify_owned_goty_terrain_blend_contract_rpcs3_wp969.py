#!/usr/bin/env python3
"""Verify the exact fail-closed WP969 terrain-blend RPCS3 boundary."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp969-terrain-blend-contract-rpcs3-0003"
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/wp969-owned-goty-terrain-blend-contract-rpcs3-v3"
    / "result.json"
)
EXPECTED_PROGRAM_SHA256 = (
    "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8"
)
EXPECTED_EBOOT_SHA256 = (
    "d440131867cd6cded095d9bfc417ac63ec870b83fff5dd0b6d60441b08246d04"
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

    config = marker_fields(
        tty, "OPENMW_PS3_WP969_TERRAIN_BLEND_CONTRACT_CONFIG"
    )
    contract = marker_fields(
        tty, "OPENMW_PS3_WP969_TERRAIN_BLEND_CONTRACT"
    )
    census = marker_fields(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS")

    expected_contract = {
        "schema": "1",
        "leaves": "33",
        "rejected": "17",
        "emitted": "16",
        "last_bridge": "20",
        "program_rejected": "16",
        "last_program": "8",
        "program_sha": EXPECTED_PROGRAM_SHA256,
        "active_units": "0x0000000000000003",
        "blend_mode": "3",
        "depth_compare": "4",
        "resource_visited": "0",
        "resource_submitted": "0",
        "base_submitted": "16",
    }
    checks = {
        "config_exact": config
        == {
            "schema": "1",
            "enabled": "1",
            "selected_layer": "1",
            "blendmap_unit": "1",
            "src": "src_alpha",
            "dst": "one",
            "depth": "equal",
            "other_blend_layers_unchanged": "1",
        },
        "contract_exact": contract == expected_contract,
        "base_still_submitted": census.get("terrain_base_submitted") == "16",
        "blend_never_submitted": (
            census.get("terrain_blend_submitted") == "0"
            and contract.get("resource_submitted") == "0"
        ),
        "ordinary_door_route_passed": (
            bool(result.get("wp961_gate_passed"))
            and result.get("wp961_destination_grid_x") == 16
            and result.get("wp961_destination_grid_y") == 4
            and result.get("wp961_post_transition_frame_world_draws") == 18
        ),
        "no_runtime_failure": (
            result.get("fatal_lines") == 0
            and result.get("cell_enomem_lines") == 0
            and "std::bad_alloc" not in tty
            and "OPENMW_PS3_FATAL" not in tty
        ),
        "stage_exact": (
            stage.get("work_package") == "WP-969"
            and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
            and bool(stage.get("terrain_blend_contract_diagnostic"))
            and bool(stage.get("terrain_blend_selected_blend_advertised"))
            and not bool(stage.get("terrain_blend_selected_submission_enabled"))
            and not bool(stage.get("physical_ps3_evidence"))
        ),
        "frame_valid": (
            bool(frame.get("passed"))
            and frame.get("width") == 1280
            and frame.get("height") == 720
            and frame.get("sha256") == image_sha256
        ),
    }
    verification = {
        "schema_version": 1,
        "work_package": "WP-969",
        "passed": all(checks.values()),
        "checks": checks,
        "terrain_blend": contract,
        "program_status": "unknown_permutation",
        "program_sha256": EXPECTED_PROGRAM_SHA256,
        "blend_contract": {
            "source": "src_alpha",
            "destination": "one",
            "depth": "equal",
            "blendmap_texture_unit": 1,
            "native_submission_enabled": False,
        },
        "frame": {
            "width": frame.get("width"),
            "height": frame.get("height"),
            "sha256": image_sha256,
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (args.evidence / "terrain-blend-verification.json")
    output.write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
