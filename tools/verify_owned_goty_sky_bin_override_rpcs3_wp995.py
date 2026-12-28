#!/usr/bin/env python3
"""Verify the WP995 supported-camera sky-bin override census."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = (
    "b532a8a5bf99c5c201035a29cf520186540c72a4f8a33e6286f279ab0d50b65e"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "f318749ec913af76752f44ce7797a12502148a466fa47bd5fe7e7d904be92d98"
)
OVERRIDE_PREFIX = "OPENMW_PS3_WP995_SKY_BIN_OVERRIDE "
CENSUS_PREFIX = "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS "
ROUTE_PREFIX = "OPENMW_PS3_ENVIRONMENT_BIN_ROUTE "
WP994_VERIFICATION = (
    ROOT
    / "reports/runtime/wp994-compound-dbvt-rpcs3-0001/"
    "compound-dbvt-verification.json"
)
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp995-ps3-sky-bin-override-census.patch"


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


def records(tty: str, prefix: str) -> list[dict[str, str]]:
    return [parse_record(line, prefix) for line in tty.splitlines() if line.startswith(prefix)]


def integer(record: dict[str, str], key: str) -> int:
    return int(record[key], 10)


def classify(override: dict[str, str], census: dict[str, str]) -> str:
    if integer(override, "enabled") != 1 or integer(override, "mode") != 2:
        return "sky_render_bin_override_not_active"
    if integer(census, "sky_leaves") > 0:
        return "sky_child_bin_override_was_route_boundary"
    return "override_renderbin_details_does_not_reach_sky_leaves"


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-door-transition-frame.ppm"
    for path in (result_path, tty_path, frame_path, WP994_VERIFICATION, OVERLAY):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    base = json.loads(result_path.read_text(encoding="utf-8"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    wp994 = json.loads(WP994_VERIFICATION.read_text(encoding="utf-8"))
    overlay = OVERLAY.read_text(encoding="utf-8")
    override_records = records(tty, OVERRIDE_PREFIX)
    census_records = records(tty, CENSUS_PREFIX)
    route_records = records(tty, ROUTE_PREFIX)
    override = override_records[0] if len(override_records) == 1 else {}
    census = census_records[0] if len(census_records) == 1 else {}
    sky_routes = [record for record in route_records if record.get("category") == "sky"]

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-995"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("initial_cell") == "Unknown Shipwreck, Cabin"
        and stage.get("sky_bin_override_release_default") is False
        and stage.get("sky_bin_override_uses_override_renderbin_details") is True
        and stage.get("wp994_compound_dbvt_bypass_retained") is True
        and stage.get("physical_hardware_target") is False
        and "wp995-sky-bin-override.enabled" in stage.get("enabled_sentinels", [])
        and "wp967-environment-census.enabled" in stage.get("enabled_sentinels", [])
        and "wp967-route-sky.enabled" in stage.get("enabled_sentinels", [])
    )
    checks["ordinary_supported_route"] = (
        base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("wp961_gate_passed") is True
        and base.get("wp961_destination_grid_x") == 16
        and base.get("wp961_destination_grid_y") == 4
        and base.get("wp961_destination_grid_matched") is True
        and base.get("wp961_post_transition_frame_world_draws", 0) > 0
        and base.get("wp961_readback_world_region_nonblack_pixels", 0) > 600000
        and base.get("fatal_lines") == 0
        and base.get("cell_enomem_lines") == 0
    )
    checks["wp994_collision_repair_baseline_accepted"] = (
        wp994.get("passed") is True
        and wp994.get("classification")
        == "ps3_nif_compound_linear_fallback_repairs_shipwreck_queries_and_placement"
        and wp994.get("compound", {}).get("dynamic_tree_after") == 0
        and wp994.get("movement_solver", {}).get("after", [None, None, None])[2]
        == 331.934204
    )
    checks["single_active_override_record"] = len(override_records) == 1 and (
        integer(override, "enabled") == 1
        and integer(override, "route_native") == 1
        and integer(override, "mode") == 2
    )
    checks["native_sky_route_requested"] = len(sky_routes) == 1 and (
        integer(sky_routes[0], "bin") == -1
        and integer(sky_routes[0], "native") == 1
    )
    checks["single_environment_census"] = len(census_records) == 1
    checks["sky_remains_absent_from_native_bridge"] = bool(census) and all(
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
        and integer(census, "terrain_base_emitted") == 16
        and integer(census, "terrain_base_submitted") == 16
        and integer(census, "terrain_blend_leaves") == 33
        and integer(census, "terrain_blend_rejected") == 0
        and integer(census, "terrain_blend_emitted") == 33
        and integer(census, "terrain_blend_submitted") == 33
    )
    checks["release_disabled_static_contract"] = (
        "wp995-sky-bin-override.enabled" in overlay
        and "osg::StateSet::OVERRIDE_RENDERBIN_DETAILS" in overlay
        and "osg::StateSet::USE_RENDERBIN_DETAILS" in overlay
        and "routeSkyNatively && skyBinOverrideSentinel != nullptr" in overlay
        and "OPENMW_PS3_WP995_SKY_BIN_OVERRIDE" in overlay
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

    complete = bool(override) and bool(census)
    classification = (
        classify(override, census)
        if complete
        else "incomplete_wp995_sky_bin_override_census"
    )
    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-995",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": classification,
        "evidence": str(evidence_dir),
        "override": {
            "enabled": integer(override, "enabled"),
            "route_native": integer(override, "route_native"),
            "render_bin_mode": integer(override, "mode"),
        }
        if override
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
                "terrain_base_rejected",
                "terrain_base_emitted",
                "terrain_base_submitted",
                "terrain_blend_leaves",
                "terrain_blend_rejected",
                "terrain_blend_emitted",
                "terrain_blend_submitted",
            )
        }
        if census
        else None,
        "frame": str(frame_path),
        "frame_sha256": sha256_file(frame_path),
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
