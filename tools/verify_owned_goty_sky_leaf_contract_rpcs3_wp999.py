#!/usr/bin/env python3
"""Verify the WP999 comprehensive pre-validation sky leaf contracts."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "44788ee0e8132dda0a6e0e44ed175979ad24c215c55840cfb19f42b69ff31e14"
EXPECTED_LINKED_ELF_SHA256 = "8f40f5f77524e32a95001f9e95922013500dbd8ed9fbd5e1298f916b3931174d"
EXPECTED_PROGRAM_SHA256 = "3d675dd734cb156d2489dc298242ae03b8a4bcd79fc1f835850152bcef28c47a"
CONFIG_PREFIX = "OPENMW_PS3_WP999_SKY_LEAF_CONTRACT "
LEAF_PREFIX = "OPENMW_PS3_WP999_SKY_LEAF "
WP998_VERIFICATION = ROOT / "reports/runtime/wp998-sky-rejections-rpcs3-0001/sky-rejections-verification.json"
BRIDGE_SOURCE = ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"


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
    return [parse_record(line, prefix) for line in text.splitlines() if line.startswith(prefix)]


def integer(record: dict[str, str], key: str) -> int:
    base = 16 if key in {"identity", "texture_mask"} else 10
    return int(record[key], base)


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-door-transition-frame.ppm"
    trace_path = evidence_dir / "sky-leaf-contract.txt"
    for path in (result_path, tty_path, frame_path, trace_path,
                 WP998_VERIFICATION, BRIDGE_SOURCE):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    trace = trace_path.read_text(encoding="utf-8")
    wp998 = json.loads(WP998_VERIFICATION.read_text(encoding="utf-8"))
    bridge = BRIDGE_SOURCE.read_text(encoding="utf-8")
    configs = records(tty, CONFIG_PREFIX)
    leaves = records(trace, LEAF_PREFIX)
    atmosphere = leaves[0] if len(leaves) > 0 else {}
    clouds = leaves[1] if len(leaves) > 1 else {}

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-999"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("sky_leaf_contract_expected_leaves") == 3
        and stage.get("sky_leaf_contract_expected_unique_geometries") == 2
        and stage.get("rendering_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp999-sky-leaf-contract.enabled" in stage.get("enabled_sentinels", [])
        and "wp998-sky-rejections.enabled" not in stage.get("enabled_sentinels", [])
    )
    checks["ordinary_supported_route"] = (
        base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("passed") is True
        and base.get("wp961_gate_passed") is True
        and base.get("wp961_destination_grid_x") == 16
        and base.get("wp961_destination_grid_y") == 4
        and base.get("wp961_readback_world_region_nonblack_pixels", 0) > 600000
        and base.get("wp961_post_transition_frame_world_draws", 0) > 0
        and base.get("fatal_lines") == 0
        and base.get("cell_enomem_lines") == 0
    )
    checks["wp998_rejection_boundary_accepted"] = (
        wp998.get("passed") is True
        and wp998.get("classification")
        == "one_sky_leaf_missing_texcoords_two_sky_leaves_require_blending"
        and wp998.get("rejections", {}).get("ordered_reason_values") == [13, 20, 20]
    )
    checks["single_active_config"] = (
        len(configs) == 1
        and integer(configs[0], "enabled") == 1
        and integer(configs[0], "capacity") == 16
    )
    checks["two_unique_geometry_records"] = (
        len(leaves) == 2
        and [integer(record, "sequence") for record in leaves] == [1, 2]
        and len({integer(record, "identity") for record in leaves}) == 2
        and [integer(record, "traversal") for record in leaves] == [15, 16]
        and all(integer(record, "bin") == -1 for record in leaves)
    )
    checks["shared_exact_unknown_sky_program"] = all(
        record.get("program_sha256") == EXPECTED_PROGRAM_SHA256
        and integer(record, "program_status") == 8
        and integer(record, "selected_id") == 255
        and record.get("selected_name") == "none"
        and integer(record, "shaders") == 3
        for record in leaves
    )
    checks["atmosphere_geometry_contract"] = (
        integer(atmosphere, "position_count") == 32
        and integer(atmosphere, "normal_count") == 32
        and integer(atmosphere, "texcoord_count") == 0
        and integer(atmosphere, "color_count") == 32
        and integer(atmosphere, "primitive_kind") == 2
        and integer(atmosphere, "primitive_mode") == 4
        and integer(atmosphere, "primitive_count") == 138
    )
    checks["cloud_geometry_contract"] = (
        integer(clouds, "position_count") == 65
        and integer(clouds, "normal_count") == 65
        and integer(clouds, "texcoord_count") == 65
        and integer(clouds, "color_count") == 65
        and integer(clouds, "primitive_kind") == 2
        and integer(clouds, "primitive_mode") == 4
        and integer(clouds, "primitive_count") == 336
    )
    checks["texture_contracts"] = (
        integer(atmosphere, "base_texture") == 1
        and integer(atmosphere, "base_image") == 1
        and integer(atmosphere, "image_width") == 1
        and integer(atmosphere, "image_height") == 1
        and integer(atmosphere, "image_format") == 6408
        and integer(clouds, "base_texture") == 1
        and integer(clouds, "base_image") == 1
        and integer(clouds, "image_width") == 512
        and integer(clouds, "image_height") == 512
        and integer(clouds, "image_format") == 32993
        and all(integer(record, "texture_mask") == 0x8001 for record in leaves)
    )
    checks["shared_alpha_depth_raster_contract"] = all(
        integer(record, "blend_enabled") == 1
        and integer(record, "blend_func") == 1
        and integer(record, "blend_src_rgb") == 770
        and integer(record, "blend_dst_rgb") == 771
        and integer(record, "blend_src_alpha") == 770
        and integer(record, "blend_dst_alpha") == 771
        and integer(record, "alpha_test") == 0
        and integer(record, "depth") == 1
        and integer(record, "depth_write") == 0
        and integer(record, "depth_func") == 515
        and integer(record, "cull") == 1
        for record in leaves
    )
    checks["viewport_material_contract"] = all(
        integer(record, "viewport") == 1
        and integer(record, "viewport_width") == 1280
        and integer(record, "viewport_height") == 720
        and integer(record, "scissor") == 0
        and integer(record, "material") == 1
        and integer(record, "states") == 11
        for record in leaves
    )
    checks["release_disabled_static_contract"] = (
        "wp999-sky-leaf-contract.enabled" in bridge
        and "openmw_ps3_wp999_sky_leaf_contract.txt" in bridge
        and "ProgramPermutationCache programCache" in bridge
        and "traceWp999SkyLeafContract(" in bridge
        and "traceWp999SkyLeafContract(\n                    mState" in bridge
    )
    checks["valid_frame_and_no_fatal"] = (
        frame_path.stat().st_size == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
        and not any(marker.casefold() in tty.casefold() for marker in (
            "OPENMW_PS3_FATAL", "Segmentation fault", "Unhandled exception", "std::bad_alloc"))
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-999",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "two_unique_sky_geometries_share_unmapped_alpha_depth_no_write_program",
        "evidence": str(evidence_dir),
        "leaf_contracts": {
            "logical_leaves_per_invocation": 3,
            "unique_geometries": len(leaves),
            "program_sha256": EXPECTED_PROGRAM_SHA256,
            "program_status": "UnknownPermutation",
            "atmosphere_missing_texcoords": True,
            "atmosphere_texture_size": [1, 1],
            "cloud_texture_size": [512, 512],
            "blend": "SRC_ALPHA,ONE_MINUS_SRC_ALPHA",
            "depth": "LEQUAL,tested,writes_disabled",
        },
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": sha256_file(frame_path),
        "tty_sha256": sha256_file(tty_path),
        "contracts_sha256": sha256_file(trace_path),
        "release_behavior_changed": False,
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
