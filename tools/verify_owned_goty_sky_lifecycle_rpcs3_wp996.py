#!/usr/bin/env python3
"""Verify the WP996 populated-sky lifecycle and native-bridge boundary."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "38a5277b85e4dd182eac493c5c8d4c91c06a25c8669a93935e98f4fddebf8baa"
EXPECTED_LINKED_ELF_SHA256 = "2f08e696d335c3cfcdbb2a4d9b52ba0ae3abe5d1fe35cbdadccfb8ebb9908c14"
LIFECYCLE_PREFIX = "OPENMW_PS3_WP996_SKY_LIFECYCLE "
CENSUS_PREFIX = "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS "
WP995_PREFIX = "OPENMW_PS3_WP995_SKY_BIN_OVERRIDE "
WP995_VERIFICATION = (
    ROOT / "reports/runtime/wp995-sky-bin-rpcs3-0001/sky-bin-verification.json"
)
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp996-ps3-sky-lifecycle-trace.patch"
SKY_MASK = 0x20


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


def hexadecimal(record: dict[str, str], key: str) -> int:
    return int(record[key], 16)


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-door-transition-frame.ppm"
    lifecycle_path = evidence_dir / "sky-lifecycle.txt"
    required_paths = (
        result_path,
        tty_path,
        frame_path,
        lifecycle_path,
        WP995_VERIFICATION,
        OVERLAY,
    )
    for path in required_paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    lifecycle_text = lifecycle_path.read_text(encoding="utf-8", errors="strict")
    wp995 = json.loads(WP995_VERIFICATION.read_text(encoding="utf-8"))
    overlay = OVERLAY.read_text(encoding="utf-8")
    tty_lifecycle = records(tty, LIFECYCLE_PREFIX)
    durable_lifecycle = records(lifecycle_text, LIFECYCLE_PREFIX)
    census_records = records(tty, CENSUS_PREFIX)
    wp995_records = records(tty, WP995_PREFIX)
    census = census_records[0] if len(census_records) == 1 else {}
    events = Counter(record.get("event", "") for record in durable_lifecycle)
    final_records = durable_lifecycle[-5:] if len(durable_lifecycle) >= 5 else []
    final_events = [record.get("event") for record in final_records]

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-996"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("initial_cell") == "Unknown Shipwreck, Cabin"
        and stage.get("sky_lifecycle_release_default") is False
        and stage.get("wp995_sky_bin_override_enabled") is False
        and stage.get("wp994_compound_dbvt_bypass_retained") is True
        and stage.get("physical_hardware_target") is False
        and "wp996-sky-lifecycle.enabled" in stage.get("enabled_sentinels", [])
        and "wp995-sky-bin-override.enabled" not in stage.get("enabled_sentinels", [])
        and "wp967-environment-census.enabled" in stage.get("enabled_sentinels", [])
    )
    checks["ordinary_supported_route"] = (
        base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("passed") is True
        and base.get("wp961_gate_passed") is True
        and base.get("wp961_destination_grid_x") == 16
        and base.get("wp961_destination_grid_y") == 4
        and base.get("wp961_destination_grid_matched") is True
        and base.get("wp961_post_transition_frame_world_draws", 0) > 0
        and base.get("wp961_readback_world_region_nonblack_pixels", 0) > 600000
        and base.get("fatal_lines") == 0
        and base.get("cell_enomem_lines") == 0
    )
    checks["wp995_negative_baseline_accepted"] = (
        wp995.get("passed") is True
        and wp995.get("classification")
        == "override_renderbin_details_does_not_reach_sky_leaves"
        and all(value == 0 for value in wp995.get("sky", {}).values())
    )
    checks["durable_trace_matches_tty_and_is_ordered"] = (
        len(durable_lifecycle) == 300
        and durable_lifecycle == tty_lifecycle
        and [integer(record, "sequence") for record in durable_lifecycle]
        == list(range(1, 301))
        and events
        == Counter(
            {
                "constructor": 1,
                "set_enabled_begin": 148,
                "set_enabled_end": 148,
                "create_begin": 1,
                "create_end": 1,
                "first_enabled_update": 1,
            }
        )
    )
    checks["exterior_creation_and_enablement_ordered"] = (
        final_events
        == [
            "set_enabled_begin",
            "create_begin",
            "create_end",
            "set_enabled_end",
            "first_enabled_update",
        ]
        and [integer(record, "sequence") for record in final_records]
        == [296, 297, 298, 299, 300]
        and integer(final_records[0], "requested") == 1
        and integer(final_records[1], "created") == 0
        and integer(final_records[2], "created") == 1
        and integer(final_records[3], "enabled") == 1
        and integer(final_records[4], "created") == 1
        and integer(final_records[4], "enabled") == 1
    )
    final = final_records[-1] if final_records else {}
    checks["sky_subtree_populated_and_attached"] = bool(final) and (
        integer(final, "early_children") == 6
        and integer(final, "sky_children") == 1
        and integer(final, "root_children") == 1
    )
    checks["sky_visible_to_mono_and_stereo_camera_masks"] = bool(final) and (
        hexadecimal(final, "early_mask") == SKY_MASK
        and hexadecimal(final, "sky_mask") == SKY_MASK
        and hexadecimal(final, "root_mask") == 0xFFFFFFFF
        and hexadecimal(final, "camera_cull") & SKY_MASK == SKY_MASK
        and hexadecimal(final, "camera_left") & SKY_MASK == SKY_MASK
        and hexadecimal(final, "camera_right") & SKY_MASK == SKY_MASK
    )
    checks["single_environment_census"] = len(census_records) == 1
    checks["populated_sky_still_absent_from_native_bridge"] = bool(census) and all(
        integer(census, key) == 0
        for key in (
            "sky_leaves",
            "sky_rejected",
            "sky_emitted",
            "sky_resource_visited",
            "sky_submitted",
            "sky_last",
        )
    )
    checks["terrain_route_regression_free"] = bool(census) and (
        integer(census, "terrain_base_leaves") == 16
        and integer(census, "terrain_base_rejected") == 0
        and integer(census, "terrain_base_submitted") == 16
        and integer(census, "terrain_blend_leaves") == 33
        and integer(census, "terrain_blend_rejected") == 0
        and integer(census, "terrain_blend_submitted") == 33
    )
    checks["wp995_override_inactive"] = (
        len(wp995_records) == 1
        and integer(wp995_records[0], "enabled") == 0
        and integer(wp995_records[0], "route_native") == 1
        and integer(wp995_records[0], "mode") == 1
        and "wp995-sky-bin-override.enabled" not in stage.get("enabled_sentinels", [])
    )
    checks["release_disabled_static_contract"] = (
        "wp996-sky-lifecycle.enabled" in overlay
        and "OPENMW_PS3_WP996_SKY_LIFECYCLE" in overlay
        and "/dev_hdd0/tmp/openmw_ps3_wp996_sky_lifecycle.txt" in overlay
        and "#if defined(__PSL1GHT__)" in overlay
        and "getCullMaskLeft" in overlay
        and "getCullMaskRight" in overlay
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

    complete = bool(final) and bool(census)
    classification = (
        "populated_enabled_mask_visible_sky_still_zero_in_environment_census"
        if complete
        else "incomplete_wp996_sky_lifecycle_trace"
    )
    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-996",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": classification,
        "evidence": str(evidence_dir),
        "lifecycle": {
            "records": len(durable_lifecycle),
            "events": dict(sorted(events.items())),
            "final_sequence": integer(final, "sequence"),
            "created": integer(final, "created"),
            "enabled": integer(final, "enabled"),
            "early_children": integer(final, "early_children"),
            "sky_children": integer(final, "sky_children"),
            "root_children": integer(final, "root_children"),
            "early_mask": hexadecimal(final, "early_mask"),
            "sky_mask": hexadecimal(final, "sky_mask"),
            "root_mask": hexadecimal(final, "root_mask"),
            "camera_cull": hexadecimal(final, "camera_cull"),
            "camera_left": hexadecimal(final, "camera_left"),
            "camera_right": hexadecimal(final, "camera_right"),
            "render_mode": integer(final, "render_mode"),
        }
        if final
        else None,
        "sky": {
            key: integer(census, key)
            for key in (
                "sky_leaves",
                "sky_rejected",
                "sky_emitted",
                "sky_resource_visited",
                "sky_submitted",
                "sky_last",
            )
        }
        if census
        else None,
        "terrain": {
            key: integer(census, key)
            for key in (
                "terrain_base_leaves",
                "terrain_base_submitted",
                "terrain_blend_leaves",
                "terrain_blend_submitted",
            )
        }
        if census
        else None,
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame": str(frame_path),
        "frame_sha256": sha256_file(frame_path),
        "tty_sha256": sha256_file(tty_path),
        "lifecycle_sha256": sha256_file(lifecycle_path),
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
