#!/usr/bin/env python3
"""Verify the WP998 ordered sky bridge rejection reasons."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "b36c2286e376327b9bad30370c871a0a05ccbf7d6ab901a9e40362f481e87a31"
EXPECTED_LINKED_ELF_SHA256 = "d6b1efa956da75a459ac6144f9f1fc63ec01d739e598ce3b0bcc286a835f2d48"
CONFIG_PREFIX = "OPENMW_PS3_WP998_SKY_REJECTIONS "
REJECTION_PREFIX = "OPENMW_PS3_WP998_SKY_REJECTION "
WP997_VERIFICATION = ROOT / "reports/runtime/wp997-render-bin-invocations-rpcs3-0001/render-bin-invocations-verification.json"
BRIDGE_HEADER = ROOT / "platform/ps3/osg/OsgRenderLeafBridge.hpp"
BRIDGE_SOURCE = ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
WORLD_SOURCE = ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
REJECT_REASON_NAMES = {
    0: "None",
    1: "InvalidStateStack",
    2: "UnsupportedBinCallback",
    3: "NullLeaf",
    4: "MissingStateGraph",
    5: "DynamicDrawable",
    6: "UnsupportedDrawable",
    7: "DrawableCallback",
    8: "MissingMatrices",
    9: "MissingPositions",
    10: "UnsupportedPositionArray",
    11: "MissingNormals",
    12: "UnsupportedNormalArray",
    13: "MissingTexCoords",
    14: "UnsupportedTexCoordArray",
    15: "UnsupportedColorArray",
    16: "MissingBaseTexture",
    17: "UnsupportedBaseTexture",
    18: "ExtraTextureUnit",
    19: "MissingProgram",
    20: "BlendingEnabled",
    21: "AlphaTestEnabled",
    22: "DepthWriteDisabled",
    23: "UnsupportedDepthFunction",
    24: "InvalidViewport",
    25: "InvalidScissor",
    26: "MissingPrimitives",
    27: "UnsupportedPrimitiveMode",
    28: "UnsupportedPrimitiveType",
    29: "InvalidPrimitiveRange",
    30: "IndexOutOfRange",
    31: "SinkRejected",
    32: "DiagnosticRouteSuppressed",
    33: "UnsupportedBlendFunction",
    34: "MissingBlendTexture",
    35: "UnsupportedBlendTexture",
}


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
    return int(record[key], 10)


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-door-transition-frame.ppm"
    rejection_path = evidence_dir / "sky-rejections.txt"
    for path in (result_path, tty_path, frame_path, rejection_path, WP997_VERIFICATION, BRIDGE_HEADER, BRIDGE_SOURCE, WORLD_SOURCE):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    trace = rejection_path.read_text(encoding="utf-8")
    wp997 = json.loads(WP997_VERIFICATION.read_text(encoding="utf-8"))
    header = BRIDGE_HEADER.read_text(encoding="utf-8")
    bridge = BRIDGE_SOURCE.read_text(encoding="utf-8")
    world = WORLD_SOURCE.read_text(encoding="utf-8")
    configs = records(tty, CONFIG_PREFIX)
    rejections = records(trace, REJECTION_PREFIX)
    reason_triplets = Counter(
        (integer(r, "reason0"), integer(r, "reason1"), integer(r, "reason2"))
        for r in rejections
    )

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-998"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("sky_rejection_reason_retention") == 8
        and stage.get("sky_rejection_expected_leaves") == 3
        and stage.get("rendering_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp998-sky-rejections.enabled" in stage.get("enabled_sentinels", [])
        and "wp997-render-bin-invocations.enabled" not in stage.get("enabled_sentinels", [])
        and "wp996-sky-lifecycle.enabled" not in stage.get("enabled_sentinels", [])
        and "wp995-sky-bin-override.enabled" not in stage.get("enabled_sentinels", [])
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
    checks["wp997_bridge_boundary_accepted"] = (
        wp997.get("passed") is True
        and wp997.get("classification")
        == "three_sky_leaves_reach_root_callback_and_all_fail_bridge_extraction"
        and wp997.get("invocations", {}).get("sky_leaves_per_invocation") == 3
        and wp997.get("invocations", {}).get("sky_rejected_per_invocation") == 3
    )
    checks["single_active_config"] = len(configs) == 1 and (
        integer(configs[0], "enabled") == 1
        and integer(configs[0], "retained") == 8
    )
    checks["durable_trace_complete_and_ordered"] = (
        len(rejections) == 2145
        and [integer(r, "sequence") for r in rejections] == list(range(1, 2146))
        and [integer(r, "invocation") for r in rejections] == list(range(150, 2295))
    )
    checks["three_rejections_retained_each_invocation"] = all(
        integer(r, "leaves") == 3
        and integer(r, "rejected") == 3
        and integer(r, "draws") == 0
        and integer(r, "reason_count") == 3
        for r in rejections
    )
    checks["stable_ordered_reason_triplet"] = reason_triplets == Counter({(13, 20, 20): 2145})
    checks["first_leaf_missing_texcoords"] = all(
        integer(r, "reason0") == 13 for r in rejections
    ) and REJECT_REASON_NAMES[13] == "MissingTexCoords"
    checks["second_and_third_leaves_require_blending"] = all(
        integer(r, "reason1") == 20
        and integer(r, "reason2") == 20
        and integer(r, "last") == 20
        for r in rejections
    ) and REJECT_REASON_NAMES[20] == "BlendingEnabled"
    checks["unused_reason_slots_zero"] = all(
        all(integer(r, f"reason{index}") == 0 for index in range(3, 8))
        for r in rejections
    )
    checks["ordinary_extractions_continue_after_initial_abort"] = (
        integer(rejections[0], "passed") == 0
        and integer(rejections[0], "aborted") == 1
        and all(integer(r, "passed") == 1 and integer(r, "aborted") == 0 for r in rejections[1:])
    )
    checks["release_disabled_static_contract"] = (
        "std::array<RejectReason, 8> skyRejectReasons" in header
        and "skyRejectReasonCount" in header
        and "mStats.skyRejectReasons[mStats.skyRejectReasonCount]" in bridge
        and "wp998-sky-rejections.enabled" in world
        and "openmw_ps3_wp998_sky_rejections.txt" in world
        and "traceWp998SkyRejections(mLastExtraction)" in world
    )
    checks["valid_frame_and_no_fatal"] = (
        frame_path.stat().st_size == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
        and not any(marker.casefold() in tty.casefold() for marker in ("OPENMW_PS3_FATAL", "Segmentation fault", "Unhandled exception", "std::bad_alloc"))
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-998",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "one_sky_leaf_missing_texcoords_two_sky_leaves_require_blending",
        "evidence": str(evidence_dir),
        "rejections": {
            "records": len(rejections),
            "first_invocation": integer(rejections[0], "invocation"),
            "last_invocation": integer(rejections[-1], "invocation"),
            "ordered_reason_values": [13, 20, 20],
            "ordered_reason_names": [REJECT_REASON_NAMES[13], REJECT_REASON_NAMES[20], REJECT_REASON_NAMES[20]],
            "stable_records": reason_triplets[(13, 20, 20)],
            "sky_draws": 0,
        },
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": sha256_file(frame_path),
        "tty_sha256": sha256_file(tty_path),
        "rejections_sha256": sha256_file(rejection_path),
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
