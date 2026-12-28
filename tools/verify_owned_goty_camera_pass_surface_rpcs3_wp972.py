#!/usr/bin/env python3
"""Verify the bounded WP972 camera/pass/frame-graph/RSX-surface evidence."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path

import verify_owned_goty_ordinary_geometry_boundary_rpcs3_wp971 as wp971
from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp972-camera-pass-surface-rpcs3-0003"
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/wp972-owned-goty-camera-pass-surface-rpcs3-v3"
    / "result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/wp972-camera-pass-surface-nativepack-v3"
    / "openmw-wp972-camera-pass-surface-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "7bf06c64c3c2a5bd2a825cea2cf6cbd964207e078ee2b72d508d6a1d9bbd0d18"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "b7c6fab049e65967b80c0b16f73d0e0f0491ea61bb44c87f5aa2448ca8f88005"
)
EXPECTED_TRACE_SHA256 = (
    "47611eaaf50d6b9c4b5fb789271d2ec1544278ab2b9c51e9b7d98c0cd53883ae"
)
EXPECTED_TTY_SHA256 = (
    "a031f22abed3ab3148fe20123d97b98f3304b92d135954ddf01f3e49b0285781"
)
EXPECTED_FRAME_SHA256 = (
    "833aa59bf55b79fae3543ba0c5411e1f9b911d0d628df64bb3f8a5b3d38a9c79"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "ddf1c590813f38668c9b0d357000278cb3eb293ce011935bfd5a5f845ec9a0d5"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]


def parse_markers(text: str, prefix: str) -> list[dict[str, str]]:
    return [
        wp971.marker_fields(line)
        for line in text.splitlines()
        if line.startswith(prefix)
    ]


def integer(record: dict[str, object], name: str) -> int:
    return int(str(record[name]), 0)


def projection_classification(record: dict[str, object]) -> str:
    values = str(record["projection"]).split(",")
    if len(values) != 16:
        raise ValueError("ordinary geometry projection must contain sixteen values")
    return "perspective" if int(values[15], 0) == 0 else "orthographic"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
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
    bridge = parse_markers(tty, "OPENMW_PS3_WP972_BRIDGE_DRAW ")
    rsx = parse_markers(tty, "OPENMW_PS3_WP972_RSX_WORLD_DRAW ")
    frame_graph = parse_markers(tty, "OPENMW_PS3_WP972_FRAMEGRAPH ")
    backend_shadow = parse_markers(tty, "OPENMW_PS3_WP972_BACKEND_SHADOW ")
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

    ordinary_classifications = [projection_classification(record) for record in ordinary]
    expected_classifications = (
        ["orthographic"] * 15
        + ["perspective"] * 7
        + ["orthographic"] * 106
    )
    projection_counts = collections.Counter(
        str(record["projection"]) for record in ordinary
    )
    expected_projection_counts = {
        wp971.INITIAL_ORTHOGRAPHIC: 15,
        wp971.MAIN_PERSPECTIVE: 7,
        wp971.EXTERIOR_ORTHOGRAPHIC_A: 53,
        wp971.EXTERIOR_ORTHOGRAPHIC_B: 53,
    }

    alignment_mismatches: list[dict[str, object]] = []
    source_bridge_alignment = len(ordinary) == len(bridge) == 128
    if source_bridge_alignment:
        for index, (source, osg, device) in enumerate(
            zip(ordinary, bridge, rsx, strict=True), start=1
        ):
            fields = {
                "source_ordinal": integer(source, "ordinal"),
                "bridge_ordinal": integer(osg, "ordinal"),
                "rsx_ordinal": integer(device, "ordinal"),
                "source_sequence": integer(source, "sequence"),
                "bridge_sequence": integer(osg, "sequence"),
                "source_traversal": integer(source, "traversal"),
                "bridge_traversal": integer(osg, "traversal"),
                "source_mesh": integer(source, "mesh"),
                "bridge_mesh": integer(osg, "mesh"),
                "source_geometry": integer(source, "geometry"),
                "rsx_geometry": integer(device, "geometry"),
                "source_projection": ordinary_classifications[index - 1],
                "bridge_projection": osg["projection"],
                "rsx_projection": device["projection"],
            }
            if not (
                fields["source_ordinal"]
                == fields["bridge_ordinal"]
                == fields["rsx_ordinal"]
                == index
                and fields["source_sequence"] == fields["bridge_sequence"]
                and fields["source_traversal"] == fields["bridge_traversal"]
                and fields["source_mesh"] == fields["bridge_mesh"]
                and fields["source_projection"] == fields["bridge_projection"]
            ):
                alignment_mismatches.append({"ordinal": index, **fields})
        source_bridge_alignment = not alignment_mismatches
    source_rsx_pairs = {
        (integer(record, "geometry"), record["projection"]) for record in rsx
    }
    ordinary_rsx_pairs = {
        (integer(record, "geometry"), projection_classification(record))
        for record in ordinary
    }

    ordinal_22_position = tty.find(
        "OPENMW_PS3_WP972_BRIDGE_DRAW schema=1 ordinal=22 "
    )
    door_press_position = tty.find(
        "OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=press "
    )
    ordinal_23_position = tty.find(
        "OPENMW_PS3_WP972_BRIDGE_DRAW schema=1 ordinal=23 "
    )
    door_release_position = tty.find(
        "OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=release "
    )

    checks = {
        "trace_hash_exact": hashlib.sha256(trace_bytes).hexdigest()
        == EXPECTED_TRACE_SHA256,
        "tty_hash_exact": hashlib.sha256(tty_bytes).hexdigest()
        == EXPECTED_TTY_SHA256,
        "bounded_records_exact": len(ordinary) == len(bridge) == len(rsx) == 128
        and [integer(record, "ordinal") for record in bridge]
        == list(range(1, 129))
        and [integer(record, "ordinal") for record in rsx]
        == list(range(1, 129)),
        "source_bridge_ordinals_align": source_bridge_alignment,
        "rsx_surface_trace_covers_every_source_geometry_projection_pair": (
            ordinary_rsx_pairs.issubset(source_rsx_pairs)
        ),
        "projection_groups_exact": projection_counts == expected_projection_counts
        and ordinary_classifications == expected_classifications,
        "source_geometry_still_valid": all(
            integer(record, "submitted") == 1
            and integer(record, "index_min") >= 0
            and integer(record, "index_max") < integer(record, "vertices")
            and integer(record, "referenced") == integer(record, "count")
            and integer(record, "finite") == integer(record, "referenced")
            and integer(record, "near_zero_w") == 0
            for record in ordinary
        ),
        "world_lit_selection_preserved": all(
            record.get("original_program") == "world_lit"
            and record.get("selected_program") == "world_lit"
            for record in bridge
        ),
        "no_cascade_matches_or_shadow_bindings": all(
            integer(record, "cascade_matched") == 0
            and integer(record, "cascade") == 255
            and integer(record, "texture") == 0
            and integer(record, "unit") == 0
            and integer(record, "source_width") == 0
            and integer(record, "source_height") == 0
            and integer(record, "shadow_active_before") == 0
            and integer(record, "shadow_binding_count") == 0
            and integer(record, "sampler_uniform_mask") == 0
            and integer(record, "sampler_value_mask") == 0
            and integer(record, "texture_mask") == 0
            and integer(record, "matrix_uniform_mask") == 0
            and integer(record, "matrix_value_mask") == 0
            and integer(record, "published_matrix_mask") == 0
            for record in bridge
        ),
        "all_bridge_draws_successfully_submitted": all(
            integer(record, "prepare") == 1
            and integer(record, "emitted") == 1
            and integer(record, "submitted") == 1
            for record in bridge
        ),
        "frame_graph_and_backend_shadow_pass_absent": not frame_graph
        and not backend_shadow,
        "all_rsx_draws_on_main_display_without_shadow_state": all(
            record.get("selected_program") == "world_lit"
            and integer(record, "shadow_active") == 0
            and integer(record, "active_cascade") == 255
            and record.get("surface") == "main_display"
            and integer(record, "surface_index") in (0, 1)
            and integer(record, "surface_serial") > 0
            and integer(record, "color_offset") > 0
            and integer(record, "color_pitch") == 7680
            and integer(record, "depth_offset") > 0
            and integer(record, "depth_pitch") == 5120
            and integer(record, "width") == 1280
            and integer(record, "height") == 720
            and integer(record, "submitted") == 1
            for record in rsx
        ),
        "projection_groups_ordered_across_door_transition": (
            -1
            < ordinal_22_position
            < door_press_position
            < ordinal_23_position
            < door_release_position
        ),
        "ordinary_door_route_passed": bool(result.get("wp961_gate_passed"))
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws", 0) >= 18,
        "frame_valid": bool(frame.get("passed"))
        and frame.get("width") == 1280
        and frame.get("height") == 720
        and frame.get("sha256") == EXPECTED_FRAME_SHA256
        and frame.get("world_region_nonblack_pixels", 0) > 0,
        "no_runtime_failure": result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and "std::bad_alloc" not in tty
        and "OPENMW_PS3_FATAL" not in tty
        and "CELL_ENOMEM" not in tty,
        "stage_exact": stage.get("work_package") == "WP-972"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("camera_pass_bridge_unique_draw_limit") == 128
        and stage.get("rsx_surface_unique_draw_limit") == 128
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
        "work_package": "WP-972",
        "passed": all(checks.values()),
        "checks": checks,
        "ordinary_records": len(ordinary),
        "bridge_records": len(bridge),
        "rsx_records": len(rsx),
        "frame_graph_records": len(frame_graph),
        "backend_shadow_records": len(backend_shadow),
        "projection_counts": dict(collections.Counter(ordinary_classifications)),
        "surface_counts": dict(
            collections.Counter(record.get("surface", "") for record in rsx)
        ),
        "surface_indices": sorted(
            {integer(record, "surface_index") for record in rsx}
        ),
        "ordinary_geometry_projection_pairs": len(ordinary_rsx_pairs),
        "rsx_geometry_projection_pairs": len(source_rsx_pairs),
        "alignment_mismatch_samples": alignment_mismatches[:8],
        "color_offsets": sorted({integer(record, "color_offset") for record in rsx}),
        "depth_offsets": sorted({integer(record, "depth_offset") for record in rsx}),
        "trace_sha256": hashlib.sha256(trace_bytes).hexdigest(),
        "tty_sha256": hashlib.sha256(tty_bytes).hexdigest(),
        "frame_sha256": frame.get("sha256"),
        "linked_elf_imports": imports,
        "physical_ps3_evidence": False,
    }
    text = json.dumps(verification, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
