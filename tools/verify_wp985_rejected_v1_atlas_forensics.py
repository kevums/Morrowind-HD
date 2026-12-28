#!/usr/bin/env python3
"""Extract coordinate-regression evidence from the rejected WP985 v1 atlas."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from verify_owned_goty_contribution_atlas_rpcs3_wp985 import (
    BOUND_TOLERANCE_PIXELS,
    bbox_matches,
    exact_magenta_bbox,
    fields,
    one_record,
    ppm,
    records,
    sha256,
)
from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp985-contribution-atlas-rpcs3-0001"
DEFAULT_STAGE_V1 = (
    ROOT
    / "artifacts/diagnostics/"
    "wp985-owned-goty-contribution-atlas-rpcs3-v1/result.json"
)
DEFAULT_STAGE_V2 = (
    ROOT
    / "artifacts/diagnostics/"
    "wp985-owned-goty-contribution-atlas-rpcs3-v2/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp985-contribution-atlas-nativepack-v1/"
    "openmw-wp985-contribution-atlas-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "3fb18e25f060fd448a09c4fa63a887d17b2e47f64fddf8068ccf40b79d64031d"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "477597bbc31c2cffd3b5f4162c5f1b79b02d7f394da536c133421f2a31381005"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "445377bb7d57ffc9182672b4a948bc0a24089bb5567466d0ced928ec78802f47"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
EXPECTED_HASHES = {
    "TTY.log": "2ad44b9063a94f6c98f67e0286ed74838be81981678f0519ffc251155c727076",
    "contribution-atlas.txt": "108034ae4fff755a059bec26e160a42ba093b768599b67ca8f8f75474f036d46",
    "contribution-atlas-ready.txt": "95660bea955b03467d4934b28f50a58fd8fbe8ebc7deee622d47737ed5728a9a",
    "guest-door-transition-frame.ppm": "da26fb3c880ea22b1c65f721be56e379f24d8e4675d0e197ac3646a8e8c165c3",
    "result.json": "0159e1e66f8b815521b3258355023d9d929c657b55d8515c6f55f65bfce51e02",
}
CONFIG_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_CONFIG "
CPU_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_CPU "
RSX_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_RSX "
SUMMARY_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_SUMMARY "
READY_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_READY "


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage-v1", type=Path, default=DEFAULT_STAGE_V1)
    parser.add_argument("--stage-v2", type=Path, default=DEFAULT_STAGE_V2)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports/content/wp985-contribution-atlas-v1-forensics.json",
    )
    args = parser.parse_args()

    evidence_bytes = {
        name: (args.evidence / name).read_bytes() for name in EXPECTED_HASHES
    }
    trace = evidence_bytes["contribution-atlas.txt"].decode(
        "utf-8", errors="strict"
    )
    tty = evidence_bytes["TTY.log"].decode("utf-8", errors="replace")
    ready_text = evidence_bytes["contribution-atlas-ready.txt"].decode(
        "utf-8", errors="strict"
    )
    result = json.loads(evidence_bytes["result.json"].decode("utf-8"))
    stage_v1 = json.loads(args.stage_v1.read_text(encoding="utf-8"))
    stage_v2 = json.loads(args.stage_v2.read_text(encoding="utf-8"))
    linked_elf_bytes = args.linked_elf.read_bytes()
    imports = inspect_linked_elf(args.linked_elf)
    sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
        encoding="utf-8"
    )
    header = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.hpp").read_text(
        encoding="utf-8"
    )

    config = one_record(trace, CONFIG_PREFIX)
    cpu_records = records(trace, CPU_PREFIX)
    rsx_records = records(trace, RSX_PREFIX)
    summary = one_record(trace, SUMMARY_PREFIX)
    ready = one_record(ready_text, READY_PREFIX)
    width, height, pixels = ppm(
        evidence_bytes["guest-door-transition-frame.ppm"]
    )
    entries = int(config.get("entries", "-1"))
    columns = int(config.get("columns", "-1"))
    rows = int(config.get("rows", "-1"))
    tile_width = int(config.get("tile_width", "-1"))
    tile_height = int(config.get("tile_height", "-1"))

    ordinals_exact = (
        [int(record.get("ordinal", "-1")) for record in cpu_records]
        == [int(record.get("ordinal", "-1")) for record in rsx_records]
        == list(range(entries))
    )
    native_contract_exact = ordinals_exact
    corrected_bounds_exact = ordinals_exact
    legacy_bounds_rejected = ordinals_exact
    metrics: list[dict[str, object]] = []
    if ordinals_exact:
        for ordinal, (cpu, rsx) in enumerate(zip(cpu_records, rsx_records)):
            tile_x = (ordinal % columns) * tile_width
            tile_y = (ordinal // columns) * tile_height
            raster_tile_y = height - tile_y - tile_height
            visible = cpu.get("visible") == "1"
            legacy_bounds = (
                float(cpu["pixel_min_x"]),
                float(cpu["pixel_min_y"]),
                float(cpu["pixel_max_x"]),
                float(cpu["pixel_max_y"]),
            )
            corrected_bounds = (
                (
                    legacy_bounds[0],
                    raster_tile_y + (legacy_bounds[1] - tile_y),
                    legacy_bounds[2],
                    raster_tile_y + (legacy_bounds[3] - tile_y),
                )
                if visible
                else (0.0, 0.0, 0.0, 0.0)
            )
            magenta_pixels, actual_bbox = exact_magenta_bbox(
                pixels,
                width,
                tile_x,
                raster_tile_y,
                tile_width,
                tile_height,
            )
            corrected_match = (not visible and magenta_pixels == 0) or (
                visible
                and magenta_pixels > 0
                and bbox_matches(actual_bbox, corrected_bounds)
            )
            legacy_match = visible and bbox_matches(actual_bbox, legacy_bounds)
            corrected_bounds_exact = corrected_bounds_exact and corrected_match
            legacy_bounds_rejected = legacy_bounds_rejected and (
                not visible or not legacy_match
            )
            native_contract_exact = native_contract_exact and (
                cpu.get("schema") == rsx.get("schema") == "1"
                and cpu.get("geometry") == rsx.get("geometry")
                and int(cpu.get("triangles", "-1")) * 3
                == int(rsx.get("count", "-2"))
                and rsx.get("viewport_x") == str(tile_x)
                and rsx.get("viewport_y") == str(tile_y)
                and rsx.get("viewport_width") == str(tile_width)
                and rsx.get("viewport_height") == str(tile_height)
                and rsx.get("scissor_x") == str(tile_x)
                and rsx.get("scissor_y") == str(tile_y)
                and rsx.get("scissor_width") == str(tile_width)
                and rsx.get("scissor_height") == str(tile_height)
                and rsx.get("vertex_program") == "world_lit"
                and rsx.get("fragment_program") == "constant_magenta"
                and rsx.get("position_attribute") == "0"
                and rsx.get("mvp_constant_index") == "0"
                and rsx.get("mvp_constant_type") == "11"
                and rsx.get("mvp_constant_count") == "4"
                and rsx.get("depth_test") == "0"
                and rsx.get("depth_write") == "0"
                and rsx.get("cull") == "none"
                and rsx.get("submitted") == "1"
            )
            metrics.append(
                {
                    "ordinal": ordinal,
                    "sequence": int(cpu["sequence"]),
                    "geometry": int(cpu["geometry"]),
                    "vertices": int(cpu["vertices"]),
                    "triangles": int(cpu["triangles"]),
                    "visible": visible,
                    "visible_triangles": int(cpu["visible_triangles"]),
                    "tile_y_bottom_origin": tile_y,
                    "raster_tile_y_top_origin": raster_tile_y,
                    "exact_magenta_pixels": magenta_pixels,
                    "actual_bbox": list(actual_bbox) if actual_bbox else None,
                    "legacy_cpu_bbox": [round(value, 4) for value in legacy_bounds],
                    "corrected_cpu_bbox": [
                        round(value, 4) for value in corrected_bounds
                    ],
                    "legacy_bounds_match": legacy_match,
                    "corrected_bounds_match": corrected_match,
                }
            )

    substantive_result_fields = (
        "passed",
        "wp961_gate_passed",
        "wp961_stage_metadata_matched",
        "wp961_door_config_enabled",
        "wp961_door_readback_config_enabled",
        "wp961_press_observed",
        "wp961_release_observed",
        "wp961_transition_complete_observed",
        "wp961_action_sequence_ordered",
        "wp961_ready_marker_observed",
        "wp961_readback_capture_logged",
        "wp961_readback_marker_passed",
        "wp961_readback_independent_passed",
        "wp961_post_transition_presentation_observed",
        "native_world_active_observed",
    )
    checks = {
        "rejected_evidence_hashes_locked": all(
            sha256(evidence_bytes[name]) == expected
            for name, expected in EXPECTED_HASHES.items()
        ),
        "v1_stage_and_linked_image_exact": stage_v1.get("work_package")
        == "WP-985"
        and stage_v1.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage_v1.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage_v1.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage_v1.get("stage_files") == 382
        and stage_v1.get("contribution_atlas_release_default") is False
        and stage_v1.get("physical_hardware_target") is False
        and stage_v1.get("rpcs3_only") is True
        and sha256(linked_elf_bytes) == EXPECTED_LINKED_ELF_SHA256
        and bool(imports.get("passed"))
        and imports.get("osabi") == 0x66
        and imports.get("import_count_total") == 640
        and imports.get("import_counts") == EXPECTED_IMPORT_COUNTS,
        "ordinary_route_passed_without_fatal": all(
            result.get(field) is True for field in substantive_result_fields
        )
        and result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws") == 18
        and result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and "FATAL" not in tty
        and "std::bad_alloc" not in tty,
        "v1_saturated_without_observed_count": config.get("schema") == "1"
        and entries == 32
        and entries == stage_v1.get("contribution_atlas_maximum_entries")
        and config.get("observed") is None
        and columns == 8
        and rows == 4
        and tile_width == 160
        and tile_height == 180
        and summary
        == {"schema": "1", "entries": "32", "submitted": "32", "marker": "1"}
        and ready
        == {"schema": "1", "entries": "32", "submitted": "32", "passed": "1"},
        "all_32_native_submission_contracts_exact": native_contract_exact,
        "legacy_top_origin_interpretation_rejected": legacy_bounds_rejected,
        "corrected_bottom_to_top_row_mapping_matches_native": corrected_bounds_exact
        and width == 1280
        and height == 720
        and sum(bool(item["visible"]) for item in metrics) == 28
        and sum(not bool(item["visible"]) for item in metrics) == 4
        and sum(int(item["exact_magenta_pixels"]) for item in metrics) == 8150,
        "v2_static_regressions_present": stage_v2.get("work_package") == "WP-985"
        and stage_v2.get("contribution_atlas_columns") == 8
        and stage_v2.get("contribution_atlas_rows") == 8
        and stage_v2.get("contribution_atlas_tile_width") == 160
        and stage_v2.get("contribution_atlas_tile_height") == 90
        and stage_v2.get("contribution_atlas_maximum_entries") == 64
        and stage_v2.get("contribution_atlas_overflow_fails_closed") is True
        and "Wp985MaximumContributionAtlasEntries = 64" in header
        and "++mWp985ContributionAtlasObservedCount" in sink
        and "if (entryCount != observedCount)" in sink
        and "Wp985AtlasFrameHeight" in sink
        and "- tileY - Wp985AtlasTileHeight" in sink,
    }
    ranked = sorted(
        metrics,
        key=lambda item: int(item["exact_magenta_pixels"]),
        reverse=True,
    )
    verification = {
        "schema_version": 1,
        "work_package": "WP-985",
        "analysis": "rejected_v1_coordinate_forensics",
        "passed": all(checks.values()),
        "checks": checks,
        "evidence": args.evidence.relative_to(ROOT).as_posix(),
        "evidence_accepted_as_complete_atlas": False,
        "metrics": {
            "entries_at_capacity": entries,
            "observed_count_recorded": False,
            "visible_entries": 28,
            "invisible_entries": 4,
            "legacy_visible_bounds_matching": sum(
                bool(item["legacy_bounds_match"]) for item in metrics
            ),
            "corrected_visible_bounds_matching": sum(
                bool(item["visible"]) and bool(item["corrected_bounds_match"])
                for item in metrics
            ),
            "invisible_tiles_empty": sum(
                not bool(item["visible"])
                and int(item["exact_magenta_pixels"]) == 0
                for item in metrics
            ),
            "total_exact_magenta_pixels": sum(
                int(item["exact_magenta_pixels"]) for item in metrics
            ),
            "bound_tolerance_pixels": BOUND_TOLERANCE_PIXELS,
            "ranked_rejected_v1_tiles": ranked,
        },
        "finding": {
            "v1_complete_identity_set_proved": False,
            "reason_v1_remains_rejected": (
                "The trace saturated its 32-entry capacity and had no independent "
                "observed count, so absence of later source submissions cannot be proved."
            ),
            "legacy_cpu_y_interpretation_correct": False,
            "corrected_raster_y_formula": "720 - tile_y - tile_height",
            "corrected_formula_matches_every_visible_native_tile": True,
            "corrected_formula_preserves_every_invisible_tile_as_empty": True,
            "v2_native_runtime_proved": False,
            "malformed_exterior_repaired": False,
        },
        "evidence_scope": {
            "rpcs3_implementation_evidence": True,
            "physical_ps3_evidence": False,
            "single_player_physical_start_to_visible_world": "pending_wp955_v1.84",
            "tes3mp_physical_start_to_visible_world": "open_not_tested",
        },
    }
    args.output.write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
