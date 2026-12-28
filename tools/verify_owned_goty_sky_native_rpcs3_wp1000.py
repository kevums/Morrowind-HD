#!/usr/bin/env python3
"""Verify WP1000 live sky uniforms and post-backend native submissions."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "c0a1405142fd907ee049524b8a7cd1dd6909d4f25ce05efa7a5df5b0b2ae7fe1"
EXPECTED_LINKED_ELF_SHA256 = "f439ee40066b65fe72f1b499632aec7bcd41c1682062992e6f63c6d1d3d4807e"
EXPECTED_PROGRAM_SHA256 = "3d675dd734cb156d2489dc298242ae03b8a4bcd79fc1f835850152bcef28c47a"
CONFIG_PREFIX = "OPENMW_PS3_WP999_SKY_LEAF_CONTRACT "
LEAF_PREFIX = "OPENMW_PS3_WP999_SKY_LEAF "
NATIVE_CONFIG_PREFIX = "OPENMW_PS3_WP1000_SKY_NATIVE "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
WP999_VERIFICATION = (
    ROOT
    / "reports/runtime/wp999-sky-leaf-contract-rpcs3-0002/sky-leaf-contract-verification.json"
)
BRIDGE_SOURCE = ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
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
    base = 16 if key in {"identity", "mesh", "texture_mask"} else 10
    return int(record[key], base)


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-door-transition-frame.ppm"
    leaf_path = evidence_dir / "sky-leaf-contract.txt"
    native_path = evidence_dir / "sky-native-submission.txt"
    required = (
        result_path,
        tty_path,
        frame_path,
        leaf_path,
        native_path,
        WP999_VERIFICATION,
        BRIDGE_SOURCE,
        SINK_SOURCE,
        BACKEND_SOURCE,
    )
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    wp999 = json.loads(WP999_VERIFICATION.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    leaf_text = leaf_path.read_text(encoding="utf-8")
    native_text = native_path.read_text(encoding="utf-8")
    configs = records(tty, CONFIG_PREFIX)
    native_configs = records(tty, NATIVE_CONFIG_PREFIX)
    leaves = records(leaf_text, LEAF_PREFIX)
    native_draws = records(native_text, NATIVE_DRAW_PREFIX)
    atmosphere = leaves[0] if len(leaves) > 0 else {}
    clouds = leaves[1] if len(leaves) > 1 else {}

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1000"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("sky_native_submissions_required") is True
        and stage.get("rendering_behavior_changed") is True
        and stage.get("physical_hardware_target") is False
        and "wp999-sky-leaf-contract.enabled" in stage.get("enabled_sentinels", [])
        and "wp1000-sky-native.enabled" in stage.get("enabled_sentinels", [])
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
    checks["wp999_contract_baseline"] = (
        wp999.get("passed") is True
        and wp999.get("classification")
        == "two_unique_sky_geometries_share_unmapped_alpha_depth_no_write_program"
    )
    checks["single_active_configs"] = (
        len(configs) == 1
        and integer(configs[0], "enabled") == 1
        and len(native_configs) == 1
        and integer(native_configs[0], "enabled") == 1
    )
    checks["two_mapped_live_leaves"] = (
        len(leaves) == 2
        and [integer(record, "sequence") for record in leaves] == [1, 2]
        and len({integer(record, "identity") for record in leaves}) == 2
        and all(
            record.get("program_sha256") == EXPECTED_PROGRAM_SHA256
            and integer(record, "program_status") == 0
            and integer(record, "selected_id") == 8
            and record.get("selected_name") == "sky"
            for record in leaves
        )
    )
    checks["live_pass_uniforms"] = (
        integer(atmosphere, "sky_pass_uniform") == 1
        and integer(atmosphere, "sky_pass") == 0
        and integer(atmosphere, "sky_opacity_uniform") == 0
        and math.isclose(float(atmosphere["sky_opacity"]), 1.0)
        and integer(clouds, "sky_pass_uniform") == 1
        and integer(clouds, "sky_pass") == 2
        and integer(clouds, "sky_opacity_uniform") == 1
        and math.isclose(float(clouds["sky_opacity"]), 1.0)
    )
    checks["resolved_leaf_contracts"] = (
        [integer(record, "position_count") for record in leaves] == [32, 65]
        and [integer(record, "texcoord_count") for record in leaves] == [0, 65]
        and [integer(record, "primitive_count") for record in leaves] == [138, 336]
        and [integer(record, "image_width") for record in leaves] == [1, 512]
        and [integer(record, "image_height") for record in leaves] == [1, 512]
        and all(integer(record, "texture_mask") == 0x8001 for record in leaves)
        and all(
            integer(record, "blend_src_rgb") == 770
            and integer(record, "blend_dst_rgb") == 771
            and integer(record, "depth_write") == 0
            and integer(record, "depth_func") == 515
            for record in leaves
        )
    )
    checks["two_post_backend_submissions"] = (
        len(native_draws) == 2
        and [integer(record, "sequence") for record in native_draws] == [1, 2]
        and [integer(record, "mesh") for record in native_draws]
        == [integer(record, "identity") for record in leaves]
        and all(integer(record, "program") == 8 for record in native_draws)
        and all(integer(record, "submitted") == 1 for record in native_draws)
        and [integer(record, "sky_pass") for record in native_draws] == [0, 2]
        and all(math.isclose(float(record["sky_opacity"]), 1.0) for record in native_draws)
    )
    checks["native_packet_contracts"] = (
        [integer(record, "vertices") for record in native_draws] == [32, 65]
        and [integer(record, "indices") for record in native_draws] == [138, 336]
        and [integer(record, "texcoords") for record in native_draws] == [0, 1]
        and [integer(record, "texture_width") for record in native_draws] == [1, 512]
        and [integer(record, "texture_height") for record in native_draws] == [1, 512]
        and [integer(record, "texture_bytes") for record in native_draws] == [4, 1048576]
        and all(
            integer(record, "depth_test") == 1
            and integer(record, "depth_write") == 0
            and integer(record, "depth_compare") == 1
            and integer(record, "blend_mode") == 1
            and integer(record, "alpha_test") == 0
            and integer(record, "texture_mask") == 0x8001
            for record in native_draws
        )
    )
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (BRIDGE_SOURCE, SINK_SOURCE, BACKEND_SOURCE)
    )
    checks["static_fail_closed_and_submission_boundary"] = all(
        marker in source
        for marker in (
            "UnsupportedSkyPass",
            "MissingSkyOpacity",
            "ProgramId::Sky",
            "traceWp1000SkyNativeSubmission(",
            "if (!mBackend.submit(packet))",
            "bool RsxNativeWorldBackend::submitSky(",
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
        "work_package": "WP-1000",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "live_pass0_atmosphere_and_pass2_clouds_reach_native_rsx_backend",
        "evidence": str(evidence_dir),
        "live_sky": {
            "program_sha256": EXPECTED_PROGRAM_SHA256,
            "program_id": 8,
            "atmosphere_pass": 0,
            "cloud_pass": 2,
            "atmosphere_opacity": 1.0,
            "cloud_opacity": 1.0,
            "native_submissions": len(native_draws),
        },
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": sha256_file(frame_path),
        "tty_sha256": sha256_file(tty_path),
        "leaf_trace_sha256": sha256_file(leaf_path),
        "native_trace_sha256": sha256_file(native_path),
        "release_behavior_changed": True,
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
