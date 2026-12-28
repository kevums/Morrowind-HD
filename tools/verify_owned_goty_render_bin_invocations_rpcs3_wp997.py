#!/usr/bin/env python3
"""Verify the WP997 native render-bin invocation census."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "90ac2a66c5d05aa5235b166db9e496a35d07812116fde562d868a016001e30e9"
EXPECTED_LINKED_ELF_SHA256 = "2705bc5698abf58eb89d0ed5c0d67c8db6ff2e4ee3bee4b8439772a784f7ea69"
CONFIG_PREFIX = "OPENMW_PS3_WP997_RENDER_BIN_INVOCATIONS "
INVOCATION_PREFIX = "OPENMW_PS3_WP997_RENDER_BIN_INVOCATION "
CENSUS_PREFIX = "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS "
WP996_VERIFICATION = (
    ROOT / "reports/runtime/wp996-sky-lifecycle-rpcs3-0001/sky-lifecycle-verification.json"
)
SOURCE = ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_record(line: str, prefix: str) -> dict[str, str]:
    if not line.startswith(prefix):
        raise ValueError(f"record does not start with {prefix!r}")
    record: dict[str, str] = {}
    for token in line[len(prefix) :].split():
        if "=" not in token:
            raise ValueError(f"non-key token: {token}")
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
    invocation_path = evidence_dir / "render-bin-invocations.txt"
    for path in (
        result_path,
        tty_path,
        frame_path,
        invocation_path,
        WP996_VERIFICATION,
        SOURCE,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    invocation_text = invocation_path.read_text(encoding="utf-8")
    wp996 = json.loads(WP996_VERIFICATION.read_text(encoding="utf-8"))
    source = SOURCE.read_text(encoding="utf-8")
    configs = records(tty, CONFIG_PREFIX)
    invocations = records(invocation_text, INVOCATION_PREFIX)
    census_records = records(tty, CENSUS_PREFIX)
    census = census_records[0] if len(census_records) == 1 else {}
    sky_invocations = [r for r in invocations if integer(r, "sky_leaves") != 0]
    no_sky_invocations = [r for r in invocations if integer(r, "sky_leaves") == 0]
    first_sky = sky_invocations[0] if sky_invocations else {}
    before_sky = (
        invocations[integer(first_sky, "sequence") - 2] if first_sky else {}
    )
    bin_counts = Counter(integer(r, "bin") for r in invocations)

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-997"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("initial_cell") == "Unknown Shipwreck, Cabin"
        and stage.get("render_bin_invocation_limit") == 16384
        and stage.get("rendering_behavior_changed") is False
        and stage.get("wp995_sky_bin_override_enabled") is False
        and stage.get("wp996_sky_lifecycle_enabled") is False
        and stage.get("physical_hardware_target") is False
        and "wp997-render-bin-invocations.enabled" in stage.get("enabled_sentinels", [])
        and "wp995-sky-bin-override.enabled" not in stage.get("enabled_sentinels", [])
        and "wp996-sky-lifecycle.enabled" not in stage.get("enabled_sentinels", [])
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
    checks["wp996_lifecycle_baseline_accepted"] = (
        wp996.get("passed") is True
        and wp996.get("classification")
        == "populated_enabled_mask_visible_sky_still_zero_in_environment_census"
        and wp996.get("lifecycle", {}).get("early_children") == 6
        and wp996.get("lifecycle", {}).get("enabled") == 1
    )
    checks["single_active_config"] = len(configs) == 1 and (
        integer(configs[0], "enabled") == 1
        and integer(configs[0], "limit") == 16384
    )
    checks["durable_trace_complete_and_ordered"] = (
        len(invocations) == 3478
        and [integer(r, "sequence") for r in invocations]
        == list(range(1, 3479))
        and len(invocations) < 16384
    )
    checks["one_root_callback_not_separate_sky_callback"] = (
        bin_counts == Counter({0: 3478})
        and all(integer(r, "callback_self") == 1 for r in invocations)
        and not any(integer(r, "bin") == -1 for r in invocations)
    )
    checks["pre_sky_environment_snapshot_explains_wp967_zero"] = (
        bool(before_sky)
        and integer(before_sky, "sequence") == 148
        and integer(before_sky, "child_sky_bin") == 0
        and integer(before_sky, "sky_leaves") == 0
        and integer(before_sky, "terrain_base_leaves") == 16
        and integer(before_sky, "terrain_blend_leaves") == 33
        and bool(census)
        and integer(census, "sky_leaves") == 0
        and integer(census, "terrain_base_leaves") == 16
        and integer(census, "terrain_blend_leaves") == 33
    )
    checks["sky_bin_enters_same_root_callback_at_sequence_149"] = (
        bool(first_sky)
        and integer(first_sky, "sequence") == 149
        and integer(first_sky, "bin") == 0
        and integer(first_sky, "children") == 5
        and integer(first_sky, "child_negative") == 1
        and integer(first_sky, "child_min") == -1
        and integer(first_sky, "child_sky_bin") == 1
        and integer(first_sky, "child_callback_self") == 1
    )
    checks["sky_leaves_persist_after_exterior_transition"] = (
        len(no_sky_invocations) == 148
        and len(sky_invocations) == 3330
        and all(integer(r, "sky_leaves") == 3 for r in sky_invocations)
        and all(integer(r, "child_sky_bin") == 1 for r in sky_invocations)
        and all(integer(r, "child_callback_self") == 1 for r in sky_invocations)
    )
    checks["all_three_sky_leaves_rejected_before_emission"] = (
        len(sky_invocations) == 3330
        and all(integer(r, "sky_rejected") == 3 for r in sky_invocations)
        and all(integer(r, "sky_draws") == 0 for r in sky_invocations)
    )
    checks["later_terrain_and_ordinary_world_continue"] = (
        any(
            integer(r, "sky_leaves") == 3
            and integer(r, "terrain_base_leaves") >= 3
            and integer(r, "terrain_blend_leaves") >= 8
            and integer(r, "extracted_draws") >= 14
            and integer(r, "passed") == 1
            and integer(r, "aborted") == 0
            for r in sky_invocations
        )
    )
    checks["release_disabled_static_contract"] = (
        "wp997-render-bin-invocations.enabled" in source
        and "openmw_ps3_wp997_render_bin_invocations.txt" in source
        and "Wp997RenderBinInvocationsLimit = 16384" in source
        and "traceWp997RenderBinInvocation(*bin, this, mLastExtraction)" in source
        and "#if defined(__PSL1GHT__)" in source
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
        "work_package": "WP-997",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "three_sky_leaves_reach_root_callback_and_all_fail_bridge_extraction",
        "evidence": str(evidence_dir),
        "invocations": {
            "records": len(invocations),
            "root_bin_counts": dict(sorted(bin_counts.items())),
            "without_sky": len(no_sky_invocations),
            "with_sky": len(sky_invocations),
            "first_sky_sequence": integer(first_sky, "sequence"),
            "sky_leaves_per_invocation": integer(first_sky, "sky_leaves"),
            "sky_rejected_per_invocation": integer(first_sky, "sky_rejected"),
            "sky_draws_per_invocation": integer(first_sky, "sky_draws"),
            "child_sky_bin": integer(first_sky, "child_sky_bin"),
            "child_sky_callback_self": integer(first_sky, "child_callback_self"),
        }
        if first_sky
        else None,
        "wp967_snapshot_sequence_boundary": 148,
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": sha256_file(frame_path),
        "tty_sha256": sha256_file(tty_path),
        "invocations_sha256": sha256_file(invocation_path),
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
