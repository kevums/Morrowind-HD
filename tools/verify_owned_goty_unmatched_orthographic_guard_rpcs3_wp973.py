#!/usr/bin/env python3
"""Verify the WP973 unmatched-orthographic WorldLit causal A/B."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path

import verify_owned_goty_camera_pass_surface_rpcs3_wp972 as wp972
import verify_owned_goty_ordinary_geometry_boundary_rpcs3_wp971 as wp971
from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp973-unmatched-orthographic-guard-rpcs3-0001"
)
DEFAULT_BASELINE_EVIDENCE = (
    ROOT / "reports/runtime/wp972-camera-pass-surface-rpcs3-0003"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/wp973-owned-goty-unmatched-orthographic-guard-rpcs3-v1"
    / "result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/wp973-unmatched-orthographic-guard-nativepack-v1"
    / "openmw-wp973-unmatched-orthographic-guard-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "8ce055958fbc4c65eccf6c99c45042443ae552d42540ae5a2e93bd6b17b3dec3"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "1810e7df0d58c504b504fbf88d719eefa0267fc47dd0ee53635e05716ee6e247"
)
EXPECTED_TRACE_SHA256 = (
    "ecf679421689e7ac93a6fdfd6e8974dec3bf5278c428e0c9a82871ca9fd9f259"
)
EXPECTED_TTY_SHA256 = (
    "b4f4415f84cb1539e0397429a0340e297105fef411f83ebe0f7e5e7eebc8e8b0"
)
EXPECTED_BASELINE_FRAME_SHA256 = (
    "833aa59bf55b79fae3543ba0c5411e1f9b911d0d628df64bb3f8a5b3d38a9c79"
)
EXPECTED_GUARD_FRAME_SHA256 = (
    "7336e4946bf73d4c5addc09d725cdc8d04fdc71393b2511e4a4c8f5fc2ffd548"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "25738eea1fa2adf743a6435f4991e507f2c92cfaad8835709b6dcdae6702e881"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
EXPECTED_PROGRAM_SHA256 = (
    "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8"
)
SILHOUETTE_RGB_SUM_THRESHOLD = 320


def marker(text: str, prefix: str) -> dict[str, str]:
    records = wp972.parse_markers(text, prefix)
    return records[0] if records else {}


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    header = data.split(b"\n", 3)
    if len(header) != 4 or header[0] != b"P6" or header[2] != b"255":
        raise ValueError(f"unsupported PPM header: {path}")
    width, height = (int(value) for value in header[1].split())
    pixels = header[3]
    if len(pixels) != width * height * 3:
        raise ValueError(f"PPM byte count does not match dimensions: {path}")
    return width, height, pixels


def compare_frames(baseline_path: Path, guard_path: Path) -> dict[str, object]:
    baseline_width, baseline_height, baseline = read_ppm(baseline_path)
    guard_width, guard_height, guard = read_ppm(guard_path)
    if (baseline_width, baseline_height) != (guard_width, guard_height):
        raise ValueError("baseline and guard frame dimensions differ")

    identical_pixels = 0
    silhouette_different_pixels = 0
    silhouette_pixels = 0
    cream_to_gray_pixels = 0
    baseline_cream = bytes.fromhex("f5ebe0")
    guard_gray = bytes.fromhex("8f9295")
    for offset in range(0, len(baseline), 3):
        baseline_pixel = baseline[offset : offset + 3]
        guard_pixel = guard[offset : offset + 3]
        identical_pixels += baseline_pixel == guard_pixel
        baseline_dark = sum(baseline_pixel) < SILHOUETTE_RGB_SUM_THRESHOLD
        guard_dark = sum(guard_pixel) < SILHOUETTE_RGB_SUM_THRESHOLD
        silhouette_pixels += baseline_dark
        silhouette_different_pixels += baseline_dark != guard_dark
        cream_to_gray_pixels += (
            baseline_pixel == baseline_cream and guard_pixel == guard_gray
        )

    pixel_count = baseline_width * baseline_height
    return {
        "width": baseline_width,
        "height": baseline_height,
        "pixel_count": pixel_count,
        "identical_pixels": identical_pixels,
        "different_pixels": pixel_count - identical_pixels,
        "silhouette_rgb_sum_threshold": SILHOUETTE_RGB_SUM_THRESHOLD,
        "silhouette_pixels": silhouette_pixels,
        "silhouette_different_pixels": silhouette_different_pixels,
        "cream_to_gray_pixels": cream_to_gray_pixels,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument(
        "--baseline-evidence", type=Path, default=DEFAULT_BASELINE_EVIDENCE
    )
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    tty_bytes = (args.evidence / "TTY.log").read_bytes()
    tty = tty_bytes.decode("utf-8", errors="replace")
    trace_bytes = (
        args.evidence / "guest-ordinary-geometry-boundary.txt"
    ).read_bytes()
    ordinary = wp971.parse_trace(trace_bytes.decode("utf-8"))
    guard = wp972.parse_markers(
        tty, "OPENMW_PS3_WP973_ORTHOGRAPHIC_GUARD "
    )
    bridge = wp972.parse_markers(tty, "OPENMW_PS3_WP972_BRIDGE_DRAW ")
    rsx = wp972.parse_markers(tty, "OPENMW_PS3_WP972_RSX_WORLD_DRAW ")
    frame_graph = wp972.parse_markers(tty, "OPENMW_PS3_WP972_FRAMEGRAPH ")
    backend_shadow = wp972.parse_markers(
        tty, "OPENMW_PS3_WP972_BACKEND_SHADOW "
    )
    terrain_resource = marker(
        tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE "
    )
    terrain_native = marker(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_NATIVE ")
    environment = marker(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS ")
    result = json.loads(
        (args.evidence / "result.json").read_text(encoding="utf-8-sig")
    )
    frame = json.loads(
        (args.evidence / "door-transition-frame-verification.json").read_text(
            encoding="utf-8-sig"
        )
    )
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    linked_elf_bytes = args.linked_elf.read_bytes()
    imports = inspect_linked_elf(args.linked_elf)

    baseline_frame_path = args.baseline_evidence / "guest-door-transition-frame.ppm"
    guard_frame_path = args.evidence / "guest-door-transition-frame.ppm"
    baseline_frame_sha256 = hashlib.sha256(baseline_frame_path.read_bytes()).hexdigest()
    guard_frame_sha256 = hashlib.sha256(guard_frame_path.read_bytes()).hexdigest()
    frame_comparison = compare_frames(baseline_frame_path, guard_frame_path)

    expected_guard_classifications = (
        ["orthographic"] * 15
        + ["perspective"] * 7
        + ["orthographic"] * 106
    )
    ordinary_classifications = [
        wp972.projection_classification(record) for record in ordinary
    ]
    guard_classifications = [record.get("projection") for record in guard]
    alignment_mismatches: list[dict[str, object]] = []
    source_submission_alignment = len(ordinary) == len(bridge) == 128
    if source_submission_alignment:
        for ordinal, (source, osg) in enumerate(
            zip(ordinary, bridge, strict=True), start=1
        ):
            fields = {
                "source_ordinal": wp972.integer(source, "ordinal"),
                "bridge_ordinal": wp972.integer(osg, "ordinal"),
                "source_sequence": wp972.integer(source, "sequence"),
                "bridge_sequence": wp972.integer(osg, "sequence"),
                "source_traversal": wp972.integer(source, "traversal"),
                "bridge_traversal": wp972.integer(osg, "traversal"),
                "source_mesh": wp972.integer(source, "mesh"),
                "bridge_mesh": wp972.integer(osg, "mesh"),
                "source_projection": ordinary_classifications[ordinal - 1],
                "bridge_projection": osg.get("projection"),
            }
            if not (
                fields["source_ordinal"]
                == fields["bridge_ordinal"]
                == ordinal
                and fields["source_sequence"] == fields["bridge_sequence"]
                and fields["source_traversal"] == fields["bridge_traversal"]
                and fields["source_mesh"] == fields["bridge_mesh"]
                and fields["source_projection"] == fields["bridge_projection"]
            ):
                alignment_mismatches.append({"ordinal": ordinal, **fields})
        source_submission_alignment = not alignment_mismatches

    suppressed = [record for record in guard if record.get("decision") == "suppressed"]
    retained = [record for record in guard if record.get("decision") == "retained"]
    checks = {
        "trace_hash_exact": hashlib.sha256(trace_bytes).hexdigest()
        == EXPECTED_TRACE_SHA256,
        "tty_hash_exact": hashlib.sha256(tty_bytes).hexdigest()
        == EXPECTED_TTY_SHA256,
        "bounded_decisions_exact": len(guard) == 128
        and [wp972.integer(record, "ordinal") for record in guard]
        == list(range(1, 129)),
        "retained_source_bridge_alignment_exact": source_submission_alignment,
        "projection_groups_exact": ordinary_classifications
        == ["perspective"] * 128
        and guard_classifications == expected_guard_classifications,
        "retained_source_geometry_still_valid": all(
            wp972.integer(record, "submitted") == 1
            and wp972.integer(record, "index_min") >= 0
            and wp972.integer(record, "index_max")
            < wp972.integer(record, "vertices")
            and wp972.integer(record, "referenced")
            == wp972.integer(record, "count")
            and wp972.integer(record, "finite")
            == wp972.integer(record, "referenced")
            and wp972.integer(record, "near_zero_w") == 0
            for record in ordinary
        ),
        "orthographic_contract_suppressed_exact": len(suppressed) == 121
        and all(
            record.get("projection") == "orthographic"
            and record.get("original_program") == "world_lit"
            and record.get("selected_program") == "world_lit"
            and wp972.integer(record, "cascade_matched") == 0
            and wp972.integer(record, "cascade") == 255
            and wp972.integer(record, "shadow_binding_count") == 0
            and wp972.integer(record, "prepare") == 0
            and wp972.integer(record, "emitted") == 0
            and wp972.integer(record, "submitted") == 0
            for record in suppressed
        ),
        "perspective_contract_retained_exact": len(retained) == 7
        and all(
            record.get("projection") == "perspective"
            and record.get("original_program") == "world_lit"
            and record.get("selected_program") == "world_lit"
            and wp972.integer(record, "cascade_matched") == 0
            and wp972.integer(record, "cascade") == 255
            and wp972.integer(record, "shadow_binding_count") == 0
            and wp972.integer(record, "prepare") == 1
            and wp972.integer(record, "emitted") == 1
            and wp972.integer(record, "submitted") == 1
            for record in retained
        ),
        "only_perspective_worldlit_reaches_rsx_trace": len(bridge) == len(rsx) == 128
        and [wp972.integer(record, "ordinal") for record in rsx]
        == list(range(1, 129))
        and all(
            record.get("projection") == "perspective"
            and record.get("original_program") == "world_lit"
            and record.get("selected_program") == "world_lit"
            and wp972.integer(record, "prepare") == 1
            and wp972.integer(record, "emitted") == 1
            and wp972.integer(record, "submitted") == 1
            for record in bridge
        )
        and all(
            record.get("projection") == "perspective"
            and record.get("selected_program") == "world_lit"
            and record.get("surface") == "main_display"
            and wp972.integer(record, "shadow_active") == 0
            and wp972.integer(record, "active_cascade") == 255
            and wp972.integer(record, "submitted") == 1
            for record in rsx
        ),
        "frame_graph_and_backend_shadow_pass_absent": not frame_graph
        and not backend_shadow,
        "accepted_terrain_paths_retained": terrain_resource.get("program")
        == "terrain_blend"
        and terrain_resource.get("program_sha") == EXPECTED_PROGRAM_SHA256
        and terrain_resource.get("resource_submitted") == "15"
        and terrain_resource.get("base_submitted") == "16"
        and terrain_native.get("program") == "terrain_blend"
        and environment.get("terrain_base_submitted") == "16"
        and environment.get("terrain_blend_submitted") == "15",
        "ordinary_door_route_passed": bool(result.get("wp961_gate_passed"))
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws", 0) >= 18,
        "guard_frame_valid": bool(frame.get("passed"))
        and frame.get("width") == 1280
        and frame.get("height") == 720
        and frame.get("sha256") == EXPECTED_GUARD_FRAME_SHA256
        and guard_frame_sha256 == EXPECTED_GUARD_FRAME_SHA256
        and frame.get("world_region_nonblack_pixels", 0) > 0,
        "baseline_frame_exact": baseline_frame_sha256
        == EXPECTED_BASELINE_FRAME_SHA256,
        "malformed_silhouette_unchanged": frame_comparison["silhouette_pixels"]
        == 659072
        and frame_comparison["silhouette_different_pixels"] == 0,
        "background_clear_changed_not_repaired": frame_comparison[
            "cream_to_gray_pixels"
        ]
        == 260249
        and frame_comparison["different_pixels"] == 595755,
        "no_runtime_failure": result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and "std::bad_alloc" not in tty
        and "OPENMW_PS3_FATAL" not in tty
        and "CELL_ENOMEM" not in tty,
        "stage_exact": stage.get("work_package") == "WP-973"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("orthographic_guard_unique_decision_limit") == 128
        and bool(stage.get("orthographic_guard_requires_unmatched_cascade"))
        and bool(stage.get("orthographic_guard_requires_zero_shadow_bindings"))
        and bool(stage.get("perspective_worldlit_retained"))
        and not bool(stage.get("release_default"))
        and not bool(stage.get("physical_ps3_evidence")),
        "linked_elf_hash_exact": hashlib.sha256(linked_elf_bytes).hexdigest()
        == EXPECTED_LINKED_ELF_SHA256,
        "linked_elf_import_table_exact": bool(imports["passed"])
        and imports["osabi"] == 0x66
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS
        and imports["import_count_total"] == 640,
    }

    verification = {
        "schema_version": 1,
        "work_package": "WP-973",
        "passed": all(checks.values()),
        "checks": checks,
        "ordinary_records": len(ordinary),
        "guard_records": len(guard),
        "suppressed_records": len(suppressed),
        "retained_records": len(retained),
        "bridge_records": len(bridge),
        "rsx_records": len(rsx),
        "frame_graph_records": len(frame_graph),
        "backend_shadow_records": len(backend_shadow),
        "projection_counts": dict(collections.Counter(guard_classifications)),
        "decision_counts": dict(
            collections.Counter(record.get("decision", "") for record in guard)
        ),
        "retained_source_bridge_alignment_mismatch_samples": (
            alignment_mismatches[:8]
        ),
        "frame_comparison": frame_comparison,
        "baseline_frame_sha256": baseline_frame_sha256,
        "guard_frame_sha256": guard_frame_sha256,
        "trace_sha256": hashlib.sha256(trace_bytes).hexdigest(),
        "tty_sha256": hashlib.sha256(tty_bytes).hexdigest(),
        "linked_elf_imports": imports,
        "causal_candidate_supported": False,
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    text = json.dumps(verification, indent=2, sort_keys=True) + "\n"
    output = args.output or (
        args.evidence / "unmatched-orthographic-guard-verification.json"
    )
    output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
