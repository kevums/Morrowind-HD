#!/usr/bin/env python3
"""Verify the corrected WP985 per-source WorldLit contribution atlas."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp985-contribution-atlas-rpcs3-0004"
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp985-owned-goty-contribution-atlas-rpcs3-v3/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp985-contribution-atlas-nativepack-v3/"
    "openmw-wp985-contribution-atlas-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "11f1d372e54ee814afb59bc5d554c1e23d94a4600e4c49fc47ccf1fa84472b0c"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "e8f9498e3ae406653dd95a6e71b034d11fe8da754305f1f107e17fb15026bfd9"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "e1fa49fcf9f190db061bc1254aa02e3f73615064aaa13c076ea72c39bcccb2a2"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
EVIDENCE_HASH_FILES = (
    "TTY.log",
    "contribution-atlas.txt",
    "contribution-atlas-ready.txt",
    "guest-door-transition-frame.ppm",
    "result.json",
)
EXPECTED_EVIDENCE_HASHES = {
    "TTY.log": "47eeffe6e082d7727446c1cc63e62989954f4518d130525fa5bf2c24f236f051",
    "contribution-atlas.txt": "a33b42fd978d209032bd66a3dd72066a4fdad274ebb5444755aaeb1c3bc257ae",
    "contribution-atlas-ready.txt": "1a5c9b74d5a3d1698fff2ca3b49ecf87c22377529ec5051d56c5f3673ee5eadb",
    "guest-door-transition-frame.ppm": "2e1d78e5fb4ad3ed7b480e609fcbe19fc88e922289588ce5c8ac93e07f539225",
    "result.json": "9ca1e0d47666a0c7ab3730f1cbce38c45897cf3f767ce8abde1e2ce26dc82122",
}
CONFIG_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_CONFIG "
CPU_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_CPU "
RSX_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_RSX "
SUMMARY_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_SUMMARY "
READY_PREFIX = "OPENMW_PS3_WP985_CONTRIBUTION_ATLAS_READY "
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
ATLAS_COLUMNS = 8
ATLAS_ROWS = 8
TILE_WIDTH = 160
TILE_HEIGHT = 90
MINIMUM_ENTRIES = 10
MAXIMUM_ENTRIES = 64
BOUND_TOLERANCE_PIXELS = 2.0


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fields(line: str) -> dict[str, str]:
    return dict(re.findall(r"([A-Za-z0-9_]+)=([^\s]+)", line))


def records(text: str, prefix: str) -> list[dict[str, str]]:
    return [fields(line) for line in text.splitlines() if line.startswith(prefix)]


def one_record(text: str, prefix: str) -> dict[str, str]:
    matches = records(text, prefix)
    return matches[0] if len(matches) == 1 else {}


def ppm(data: bytes) -> tuple[int, int, bytes]:
    header_end = data.find(b"\n255\n")
    if header_end < 0:
        raise ValueError("unsupported PPM header")
    header = data[:header_end].splitlines()
    if len(header) != 2 or header[0] != b"P6":
        raise ValueError("unsupported PPM layout")
    width, height = map(int, header[1].split())
    pixels = data[header_end + len(b"\n255\n") :]
    if len(pixels) != width * height * 3:
        raise ValueError("PPM payload size mismatch")
    return width, height, pixels


def integers(record: dict[str, str], *names: str) -> tuple[int, ...]:
    return tuple(int(record[name], 0) for name in names)


def floating(record: dict[str, str], *names: str) -> tuple[float, ...]:
    return tuple(float(record[name]) for name in names)


def exact_magenta_bbox(
    pixels: bytes,
    frame_width: int,
    tile_x: int,
    raster_tile_y: int,
    tile_width: int,
    tile_height: int,
) -> tuple[int, tuple[int, int, int, int] | None]:
    points: list[tuple[int, int]] = []
    for y in range(raster_tile_y, raster_tile_y + tile_height):
        for x in range(tile_x, tile_x + tile_width):
            offset = (y * frame_width + x) * 3
            if pixels[offset : offset + 3] == b"\xff\x00\xff":
                points.append((x, y))
    if not points:
        return 0, None
    return len(points), (
        min(point[0] for point in points),
        min(point[1] for point in points),
        max(point[0] for point in points),
        max(point[1] for point in points),
    )


def expected_pixel_bounds(record: dict[str, str]) -> tuple[float, ...]:
    return floating(
        record,
        "pixel_min_x",
        "pixel_min_y",
        "pixel_max_x",
        "pixel_max_y",
    )


def bbox_matches(
    actual: tuple[int, int, int, int] | None,
    expected: tuple[float, ...],
) -> bool:
    if actual is None:
        return False
    actual_edges = (actual[0], actual[1], actual[2] + 1, actual[3] + 1)
    return all(
        abs(actual_edge - expected_edge) <= BOUND_TOLERANCE_PIXELS
        for actual_edge, expected_edge in zip(actual_edges, expected)
    )


def bbox_contained(
    actual: tuple[int, int, int, int] | None,
    expected: tuple[float, ...],
) -> bool:
    """Require rasterized pixels to stay inside conservative CPU clip bounds.

    The CPU bounds are the union of projected triangle extrema.  Thin or
    degenerate triangles need not cover every outer extremum during rasterization,
    so equality of all four edges is not a valid visibility invariant.
    """
    if actual is None:
        return False
    actual_edges = (actual[0], actual[1], actual[2] + 1, actual[3] + 1)
    return (
        actual_edges[0] >= expected[0] - BOUND_TOLERANCE_PIXELS
        and actual_edges[1] >= expected[1] - BOUND_TOLERANCE_PIXELS
        and actual_edges[2] <= expected[2] + BOUND_TOLERANCE_PIXELS
        and actual_edges[3] <= expected[3] + BOUND_TOLERANCE_PIXELS
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    evidence_bytes = {
        name: (args.evidence / name).read_bytes() for name in EVIDENCE_HASH_FILES
    }
    trace = evidence_bytes["contribution-atlas.txt"].decode(
        "utf-8", errors="strict"
    )
    ready_text = evidence_bytes["contribution-atlas-ready.txt"].decode(
        "utf-8", errors="strict"
    )
    tty = evidence_bytes["TTY.log"].decode("utf-8", errors="replace")
    result = json.loads(evidence_bytes["result.json"].decode("utf-8"))
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    linked_elf_bytes = args.linked_elf.read_bytes()
    imports = inspect_linked_elf(args.linked_elf)
    width, height, pixels = ppm(
        evidence_bytes["guest-door-transition-frame.ppm"]
    )

    config = one_record(trace, CONFIG_PREFIX)
    cpu_records = records(trace, CPU_PREFIX)
    rsx_records = records(trace, RSX_PREFIX)
    summary = one_record(trace, SUMMARY_PREFIX)
    ready = one_record(ready_text, READY_PREFIX)
    entry_count = int(config.get("entries", "-1"))
    observed_count = int(config.get("observed", "-1"))
    epoch = int(config.get("epoch", "-1"))

    ordinal_contract = (
        [int(record.get("ordinal", "-1")) for record in cpu_records]
        == [int(record.get("ordinal", "-1")) for record in rsx_records]
        == list(range(entry_count))
    )
    record_contract = ordinal_contract
    raster_contract = ordinal_contract
    tile_metrics: list[dict[str, object]] = []
    if ordinal_contract:
        for ordinal, (cpu, rsx) in enumerate(zip(cpu_records, rsx_records)):
            tile_x = (ordinal % ATLAS_COLUMNS) * TILE_WIDTH
            tile_y = (ordinal // ATLAS_COLUMNS) * TILE_HEIGHT
            raster_tile_y = FRAME_HEIGHT - tile_y - TILE_HEIGHT
            visible = cpu.get("visible") == "1"
            visible_triangles = int(cpu.get("visible_triangles", "-1"))
            cpu_numbers_ok = False
            try:
                ndc = floating(
                    cpu, "ndc_min_x", "ndc_min_y", "ndc_max_x", "ndc_max_y"
                )
                predicted = expected_pixel_bounds(cpu)
                cpu_numbers_ok = all(math.isfinite(value) for value in ndc + predicted)
                if visible:
                    cpu_numbers_ok = cpu_numbers_ok and (
                        -1.0001 <= ndc[0] <= ndc[2] <= 1.0001
                        and -1.0001 <= ndc[1] <= ndc[3] <= 1.0001
                        and tile_x - 0.01 <= predicted[0] <= predicted[2] <= tile_x + TILE_WIDTH + 0.01
                        and raster_tile_y - 0.01 <= predicted[1] <= predicted[3]
                        <= raster_tile_y + TILE_HEIGHT + 0.01
                    )
                else:
                    cpu_numbers_ok = cpu_numbers_ok and ndc == (0.0, 0.0, 0.0, 0.0)
                    cpu_numbers_ok = cpu_numbers_ok and predicted == (0.0, 0.0, 0.0, 0.0)
            except (KeyError, ValueError):
                ndc = (math.nan,) * 4
                predicted = (math.nan,) * 4
            record_contract = record_contract and cpu_numbers_ok
            record_contract = record_contract and (
                cpu.get("schema") == rsx.get("schema") == "1"
                and rsx.get("epoch") == str(epoch)
                and cpu.get("geometry") == rsx.get("geometry")
                and int(cpu.get("triangles", "-1")) * 3
                == int(rsx.get("count", "-2"))
                and visible == (visible_triangles > 0)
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
            raster_contract = raster_contract and (
                integers(cpu, "tile_x", "tile_y", "raster_tile_y", "tile_width", "tile_height")
                == (tile_x, tile_y, raster_tile_y, TILE_WIDTH, TILE_HEIGHT)
                and integers(
                    rsx,
                    "viewport_x", "viewport_y", "viewport_width", "viewport_height",
                    "scissor_x", "scissor_y", "scissor_width", "scissor_height",
                )
                == (
                    tile_x, tile_y, TILE_WIDTH, TILE_HEIGHT,
                    tile_x, tile_y, TILE_WIDTH, TILE_HEIGHT,
                )
            )
            magenta_pixels, actual_bbox = exact_magenta_bbox(
                pixels, width, tile_x, raster_tile_y, TILE_WIDTH, TILE_HEIGHT
            )
            close_bounds_match = visible and magenta_pixels > 0 and bbox_matches(
                actual_bbox, predicted
            )
            bounds_contained = (not visible and magenta_pixels == 0) or (
                visible and magenta_pixels > 0 and bbox_contained(actual_bbox, predicted)
            )
            raster_contract = raster_contract and bounds_contained
            tile_metrics.append(
                {
                    "ordinal": ordinal,
                    "sequence": int(cpu.get("sequence", "-1")),
                    "traversal": int(cpu.get("traversal", "-1")),
                    "mesh": cpu.get("mesh"),
                    "primitive": cpu.get("primitive"),
                    "geometry": int(cpu.get("geometry", "-1")),
                    "vertices": int(cpu.get("vertices", "-1")),
                    "triangles": int(cpu.get("triangles", "-1")),
                    "visible_triangles": visible_triangles,
                    "visible": visible,
                    "exact_magenta_pixels": magenta_pixels,
                    "actual_bbox": list(actual_bbox) if actual_bbox else None,
                    "cpu_expected_bbox": [round(value, 4) for value in predicted],
                    "bbox_contained_within_cpu_prediction": bounds_contained,
                    "bbox_edges_match_within_two_pixels": close_bounds_match,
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
        "evidence_hashes_locked": all(
            sha256(evidence_bytes[name]) == EXPECTED_EVIDENCE_HASHES[name]
            for name in EVIDENCE_HASH_FILES
        ),
        "stage_contract_exact": stage.get("work_package") == "WP-985"
        and stage.get("stage_files") == 382
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("owner_content_linked_not_copied") is True
        and stage.get("payload_manifest_excludes_game_content") is True
        and stage.get("contribution_atlas_enabled") is True
        and stage.get("contribution_atlas_release_default") is False
        and stage.get("contribution_atlas_source_draws_submitted_first") is True
        and stage.get("contribution_atlas_source_geometry_reused") is True
        and stage.get("contribution_atlas_source_indices_reused") is True
        and stage.get("contribution_atlas_source_mvp_reused") is True
        and stage.get("contribution_atlas_columns") == ATLAS_COLUMNS
        and stage.get("contribution_atlas_rows") == ATLAS_ROWS
        and stage.get("contribution_atlas_tile_width") == TILE_WIDTH
        and stage.get("contribution_atlas_tile_height") == TILE_HEIGHT
        and stage.get("contribution_atlas_maximum_entries") == MAXIMUM_ENTRIES
        and stage.get("contribution_atlas_overflow_fails_closed") is True
        and stage.get("contribution_atlas_replays_until_door_readback") is True
        and stage.get("contribution_atlas_epoch_traced_end_to_end") is True
        and stage.get("production_rendering_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and stage.get("rpcs3_only") is True,
        "linked_image_imports_exact": sha256(linked_elf_bytes)
        == EXPECTED_LINKED_ELF_SHA256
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
        "atlas_config_summary_and_marker_exact": config.get("schema") == "1"
        and epoch >= 1
        and MINIMUM_ENTRIES <= entry_count <= MAXIMUM_ENTRIES
        and observed_count == entry_count
        and config.get("columns") == str(ATLAS_COLUMNS)
        and config.get("rows") == str(ATLAS_ROWS)
        and config.get("tile_width") == str(TILE_WIDTH)
        and config.get("tile_height") == str(TILE_HEIGHT)
        and config.get("source_submitted_first") == "1"
        and config.get("release_default") == "0"
        and config.get("replay_until_readback") == "1"
        and config.get("vertex_program") == "world_lit"
        and config.get("fragment_program") == "constant_magenta"
        and config.get("depth_test") == "0"
        and config.get("depth_write") == "0"
        and config.get("cull") == "none"
        and summary == {
            "schema": "1",
            "epoch": str(epoch),
            "entries": str(entry_count),
            "submitted": str(entry_count),
            "marker": "1",
        }
        and ready == {
            "schema": "1",
            "epoch": str(epoch),
            "entries": str(entry_count),
            "submitted": str(entry_count),
            "passed": "1",
        },
        "entry_identity_and_native_submission_exact": record_contract,
        "corrected_raster_rows_and_cpu_bounds_exact": raster_contract
        and width == FRAME_WIDTH
        and height == FRAME_HEIGHT,
        "readback_waited_for_atlas": (
            "OPENMW_PS3_WP961_DOOR_READBACK_CONFIG schema=1 enabled=1 "
            in tty
            and "wait_for_wp985=1" in tty
        ),
    }
    ranked = sorted(
        tile_metrics,
        key=lambda item: int(item["exact_magenta_pixels"]),
        reverse=True,
    )
    verification = {
        "schema_version": 1,
        "work_package": "WP-985",
        "passed": all(checks.values()),
        "checks": checks,
        "accepted_evidence": args.evidence.relative_to(ROOT).as_posix(),
        "stage_result": args.stage_result.relative_to(ROOT).as_posix(),
        "linked_elf": args.linked_elf.relative_to(ROOT).as_posix(),
        "metrics": {
            "entries": entry_count,
            "observed": observed_count,
            "captured_epoch": epoch,
            "visible_entries": sum(bool(item["visible"]) for item in tile_metrics),
            "nonempty_native_tiles": sum(
                int(item["exact_magenta_pixels"]) > 0 for item in tile_metrics
            ),
            "native_bboxes_contained_within_cpu_prediction": sum(
                bool(item["bbox_contained_within_cpu_prediction"])
                for item in tile_metrics
                if bool(item["visible"])
            ),
            "native_bboxes_with_all_edges_close": sum(
                bool(item["bbox_edges_match_within_two_pixels"])
                for item in tile_metrics
                if bool(item["visible"])
            ),
            "total_exact_magenta_pixels": sum(
                int(item["exact_magenta_pixels"]) for item in tile_metrics
            ),
            "ranked_source_contributors": ranked,
        },
        "finding": {
            "production_worldlit_geometry_index_mvp_path_reaches_native_raster": checks[
                "corrected_raster_rows_and_cpu_bounds_exact"
            ],
            "native_pixels_stay_within_cpu_homogeneous_clip_bounds": checks[
                "corrected_raster_rows_and_cpu_bounds_exact"
            ],
            "source_identity_pixels_ranked": checks[
                "corrected_raster_rows_and_cpu_bounds_exact"
            ],
            "malformed_exterior_repaired": False,
            "production_rendering_change_adopted": False,
        },
        "next_gate": {
            "work_package": "WP-986",
            "scope": (
                "use the ranked WP985 source contributors for one bounded "
                "full-frame identity-color or suppression A/B; do not infer "
                "semantic mesh names from atlas coverage alone"
            ),
            "behavior_change": False,
        },
        "evidence_scope": {
            "rpcs3_implementation_evidence": True,
            "physical_ps3_evidence": False,
            "single_player_physical_start_to_visible_world": "pending_wp955_v1.84",
            "tes3mp_physical_start_to_visible_world": "open_not_tested",
            "shared_engine_infrastructure": True,
            "tes3mp_extra_session_network_layer": True,
        },
        "linked_elf_imports": imports,
    }
    output = args.output or (args.evidence / "verification.json")
    output.write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
