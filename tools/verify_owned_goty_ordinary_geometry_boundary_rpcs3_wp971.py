#!/usr/bin/env python3
"""Verify the bounded WP971 ordinary-geometry RPCS3 trace."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp971-ordinary-geometry-boundary-rpcs3-0006"
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/wp971-owned-goty-ordinary-geometry-boundary-rpcs3-v1"
    / "result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/wp971-ordinary-geometry-boundary-nativepack-v4"
    / "openmw-wp971-ordinary-geometry-boundary-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "4b8065081ed0509bfd00abcee3ffe5b47fbc7c5dc6791a248579521bc7939abc"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "9616f53ca79695ef60aac41c6fca29760866147ccbd59c5be6bf5ea9187ecbf4"
)
EXPECTED_TRACE_SHA256 = (
    "523e36a1f29de1ac11f00f4984f6d2f11e66ff9a0e0813b854e0bcae29f29e25"
)
EXPECTED_FRAME_SHA256 = (
    "e8ee071da30a61ac395c31da57cee4f5a63ef5e7446e591f300ec2b700bf804b"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "51574e07963292e6920d22fbfc4cf51476ad765259fffe441583c06f9c2c1d21"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]

INITIAL_ORTHOGRAPHIC = (
    "0x39800000,0x00000000,0x00000000,0x80000000,"
    "0x00000000,0x39800000,0x00000000,0x80000000,"
    "0x00000000,0x00000000,0xb903f256,0xbf80149e,"
    "0x00000000,0x00000000,0x00000000,0x3f800000"
)
MAIN_PERSPECTIVE = (
    "0x3fa646e1,0x00000000,0x00000000,0x00000000,"
    "0x00000000,0x3fddb3d7,0x00000000,0x00000000,"
    "0x00000000,0x00000000,0xbf802004,0xc0001002,"
    "0x00000000,0x00000000,0xbf800000,0x00000000"
)
EXTERIOR_ORTHOGRAPHIC_A = (
    "0x39800000,0x00000000,0x00000000,0x80000000,"
    "0x00000000,0x39800000,0x00000000,0x80000000,"
    "0x00000000,0x00000000,0xb7631a32,0xbf800238,"
    "0x00000000,0x00000000,0x00000000,0x3f800000"
)
EXTERIOR_ORTHOGRAPHIC_B = (
    "0x39800000,0x00000000,0x00000000,0x80000000,"
    "0x00000000,0x39800000,0x00000000,0x80000000,"
    "0x00000000,0x00000000,0xb7639a32,0xbf800239,"
    "0x00000000,0x00000000,0x00000000,0x3f800000"
)


def marker_fields(line: str) -> dict[str, str]:
    return dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line))


def parse_trace(text: str) -> list[dict[str, object]]:
    lines = text.splitlines()
    if len(lines) % 5 != 0:
        raise ValueError("ordinary-geometry trace is not made of five-line records")
    records: list[dict[str, object]] = []
    for offset in range(0, len(lines), 5):
        header, bounds, projection, model_view, mvp = lines[offset : offset + 5]
        if not header.startswith("OPENMW_PS3_WP971_ORDINARY_GEOMETRY "):
            raise ValueError(f"invalid trace header at line {offset + 1}")
        if not bounds.startswith("object_min="):
            raise ValueError(f"invalid trace bounds at line {offset + 2}")
        matrix_lines = {
            "projection": projection,
            "model_view": model_view,
            "mvp": mvp,
        }
        matrices: dict[str, str] = {}
        for name, line in matrix_lines.items():
            prefix = f"{name}="
            if not line.startswith(prefix):
                raise ValueError(f"invalid {name} line at {offset + 3}")
            value = line[len(prefix) :]
            if len(value.split(",")) != 16:
                raise ValueError(f"{name} must contain sixteen values")
            matrices[name] = value
        fields = marker_fields(header)
        fields.update(matrices)
        fields["bounds"] = marker_fields(bounds)
        records.append(fields)
    return records


def integer(record: dict[str, object], name: str) -> int:
    return int(str(record[name]), 0)


def parse_rsx(text: str) -> list[dict[str, str]]:
    prefix = "OPENMW_PS3_WP971_RSX_GEOMETRY "
    return [
        marker_fields(line)
        for line in text.splitlines()
        if line.startswith(prefix)
    ]


def projection_summary(
    records: list[dict[str, object]], projection: str
) -> dict[str, object]:
    selected = [record for record in records if record["projection"] == projection]
    return {
        "draws": len(selected),
        "ordinal_min": min(integer(record, "ordinal") for record in selected),
        "ordinal_max": max(integer(record, "ordinal") for record in selected),
        "sequence_min": min(integer(record, "sequence") for record in selected),
        "sequence_max": max(integer(record, "sequence") for record in selected),
        "traversal_min": min(integer(record, "traversal") for record in selected),
        "traversal_max": max(integer(record, "traversal") for record in selected),
        "referenced_vertices": sum(
            integer(record, "referenced") for record in selected
        ),
        "positive_w": sum(integer(record, "positive_w") for record in selected),
        "negative_w": sum(integer(record, "negative_w") for record in selected),
        "near_zero_w": sum(
            integer(record, "near_zero_w") for record in selected
        ),
        "inside_clip": sum(integer(record, "inside_clip") for record in selected),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    trace_path = args.evidence / "guest-ordinary-geometry-boundary.txt"
    tty = (args.evidence / "TTY.log").read_text(encoding="utf-8", errors="replace")
    trace_bytes = trace_path.read_bytes()
    records = parse_trace(trace_bytes.decode("utf-8"))
    rsx = parse_rsx(tty)
    result = json.loads((args.evidence / "result.json").read_text(encoding="utf-8"))
    frame = json.loads(
        (args.evidence / "door-transition-frame-verification.json").read_text(
            encoding="utf-8"
        )
    )
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    linked_elf_bytes = args.linked_elf.read_bytes()
    imports = inspect_linked_elf(args.linked_elf)

    projection_counts = collections.Counter(
        str(record["projection"]) for record in records
    )
    expected_projection_counts = {
        INITIAL_ORTHOGRAPHIC: 15,
        MAIN_PERSPECTIVE: 7,
        EXTERIOR_ORTHOGRAPHIC_A: 53,
        EXTERIOR_ORTHOGRAPHIC_B: 53,
    }
    initial_shadow = records[0:15]
    main_perspective = records[15:22]
    exterior_a = records[22:75]
    exterior_b = records[75:128]
    paired_exterior = all(
        (
            integer(left, "sequence"),
            integer(left, "geometry"),
            integer(left, "vertices"),
            integer(left, "count"),
            integer(left, "indexed"),
        )
        == (
            integer(right, "sequence"),
            integer(right, "geometry"),
            integer(right, "vertices"),
            integer(right, "count"),
            integer(right, "indexed"),
        )
        for left, right in zip(exterior_a, exterior_b, strict=True)
    )
    traversal_deltas = {
        integer(right, "traversal") - integer(left, "traversal")
        for left, right in zip(exterior_a, exterior_b, strict=True)
    }
    ordinal_22_position = tty.find(
        "OPENMW_PS3_WP971_ORDINARY_GEOMETRY schema=1 ordinal=22 "
    )
    door_press_position = tty.find(
        "OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=press "
    )
    ordinal_23_position = tty.find(
        "OPENMW_PS3_WP971_ORDINARY_GEOMETRY schema=1 ordinal=23 "
    )
    door_release_position = tty.find(
        "OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=release "
    )

    trace_by_geometry: dict[int, list[dict[str, object]]] = collections.defaultdict(list)
    for record in records:
        trace_by_geometry[integer(record, "geometry")].append(record)
    rsx_by_geometry = {integer(record, "geometry"): record for record in rsx}
    rsx_matches = True
    for geometry, geometry_records in trace_by_geometry.items():
        backend = rsx_by_geometry.get(geometry)
        if backend is None:
            rsx_matches = False
            break
        expected = geometry_records[0]
        if not all(
            integer(record, "vertices") == integer(expected, "vertices")
            and integer(record, "count") == integer(expected, "count")
            for record in geometry_records
        ):
            rsx_matches = False
            break
        if not (
            integer(backend, "vertices") == integer(expected, "vertices")
            and integer(backend, "indices") == integer(expected, "count")
            and integer(backend, "first") == integer(expected, "first")
            and integer(backend, "count") == integer(expected, "count")
            and integer(backend, "indexed") == integer(expected, "indexed")
            and integer(backend, "bytes")
            == integer(expected, "vertices") * 52
            + integer(expected, "count") * 2
        ):
            rsx_matches = False
            break

    checks = {
        "trace_hash_exact": hashlib.sha256(trace_bytes).hexdigest()
        == EXPECTED_TRACE_SHA256,
        "bounded_trace_exact": len(records) == 128
        and [integer(record, "ordinal") for record in records]
        == list(range(1, 129)),
        "all_draws_submitted": all(
            integer(record, "submitted") == 1 for record in records
        ),
        "index_ranges_valid": all(
            integer(record, "index_min") >= 0
            and integer(record, "index_max") < integer(record, "vertices")
            and integer(record, "referenced") == integer(record, "count")
            for record in records
        ),
        "all_clip_results_finite": all(
            integer(record, "finite") == integer(record, "referenced")
            for record in records
        ),
        "no_near_zero_w": all(
            integer(record, "near_zero_w") == 0 for record in records
        ),
        "projection_groups_exact": projection_counts == expected_projection_counts,
        "initial_orthographic_then_main_perspective": (
            all(record["projection"] == INITIAL_ORTHOGRAPHIC for record in initial_shadow)
            and all(record["projection"] == MAIN_PERSPECTIVE for record in main_perspective)
            and [integer(record, "sequence") for record in initial_shadow]
            == list(range(15))
            and [integer(record, "sequence") for record in main_perspective]
            == list(range(7))
        ),
        "two_repeated_exterior_orthographic_traversals": (
            len(exterior_a) == len(exterior_b) == 53
            and all(
                record["projection"] == EXTERIOR_ORTHOGRAPHIC_A
                for record in exterior_a
            )
            and all(
                record["projection"] == EXTERIOR_ORTHOGRAPHIC_B
                for record in exterior_b
            )
            and paired_exterior
            and traversal_deltas == {104}
        ),
        "projection_groups_ordered_across_door_transition": (
            -1
            < ordinal_22_position
            < door_press_position
            < ordinal_23_position
            < door_release_position
        ),
        "perspective_w_census_is_nontrivial": (
            sum(integer(record, "positive_w") for record in main_perspective) > 0
            and sum(integer(record, "negative_w") for record in main_perspective) > 0
        ),
        "all_orthographic_w_is_positive": all(
            integer(record, "positive_w") == integer(record, "referenced")
            and integer(record, "negative_w") == 0
            for record in initial_shadow + exterior_a + exterior_b
        ),
        "unique_geometry_matches_rsx": (
            len(trace_by_geometry) == len(rsx_by_geometry) == 53
            and rsx_matches
        ),
        "rsx_layout_exact": all(
            integer(record, "submitted") == 1
            and integer(record, "vertex_stride") == 52
            and integer(record, "position_offset") == 0
            and integer(record, "normal_offset") == 16
            and integer(record, "texcoord_offset") == 28
            and integer(record, "color_offset") == 36
            and integer(record, "index_type") == 16
            for record in rsx
        ),
        "ordinary_door_route_passed": (
            bool(result.get("wp961_gate_passed"))
            and result.get("wp961_destination_grid_x") == 16
            and result.get("wp961_destination_grid_y") == 4
            and result.get("wp961_post_transition_frame_world_draws", 0) >= 18
        ),
        "frame_valid": (
            bool(frame.get("passed"))
            and frame.get("width") == 1280
            and frame.get("height") == 720
            and frame.get("sha256") == EXPECTED_FRAME_SHA256
            and frame.get("world_region_nonblack_pixels", 0) > 0
        ),
        "no_runtime_failure": (
            result.get("fatal_lines") == 0
            and result.get("cell_enomem_lines") == 0
            and "std::bad_alloc" not in tty
            and "OPENMW_PS3_FATAL" not in tty
        ),
        "stage_exact": (
            stage.get("work_package") == "WP-971"
            and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
            and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
            and stage.get("payload_manifest_sha256")
            == EXPECTED_PAYLOAD_MANIFEST_SHA256
            and stage.get("ordinary_geometry_unique_draw_limit") == 128
            and not bool(stage.get("physical_ps3_evidence"))
        ),
        "linked_elf_hash_exact": hashlib.sha256(linked_elf_bytes).hexdigest()
        == EXPECTED_LINKED_ELF_SHA256,
        "linked_elf_import_table_exact": (
            bool(imports["passed"])
            and imports["osabi"] == 0x66
            and imports["import_counts"] == EXPECTED_IMPORT_COUNTS
            and imports["import_count_total"] == 640
        ),
    }

    verification = {
        "schema_version": 1,
        "work_package": "WP-971",
        "passed": all(checks.values()),
        "checks": checks,
        "trace": {
            "path": str(trace_path.relative_to(ROOT)),
            "bytes": len(trace_bytes),
            "sha256": hashlib.sha256(trace_bytes).hexdigest(),
            "ordinary_draw_records": len(records),
            "unique_geometry_handles": len(trace_by_geometry),
            "rsx_geometry_records": len(rsx),
            "referenced_indices": sum(
                integer(record, "referenced") for record in records
            ),
            "finite_clip_results": sum(integer(record, "finite") for record in records),
            "near_zero_w": sum(integer(record, "near_zero_w") for record in records),
        },
        "projection_groups": {
            "initial_orthographic": projection_summary(records, INITIAL_ORTHOGRAPHIC),
            "main_perspective": projection_summary(records, MAIN_PERSPECTIVE),
            "exterior_orthographic_a": projection_summary(
                records, EXTERIOR_ORTHOGRAPHIC_A
            ),
            "exterior_orthographic_b": projection_summary(
                records, EXTERIOR_ORTHOGRAPHIC_B
            ),
        },
        "finding": {
            "source_indices_valid": True,
            "source_clip_results_finite": True,
            "native_upload_and_draw_ranges_match": True,
            "ordinary_world_program_observed_in_multiple_camera_projections": True,
            "two_repeated_post_transition_orthographic_traversals": True,
            "orthographic_world_lit_draws_reach_rsx_submission": True,
            "shadow_camera_identity_inferred_not_directly_logged": True,
            "active_rsx_surface_not_logged": True,
            "malformed_rendering_root_cause_proven": False,
        },
        "linked_elf_import_table": imports,
        "frame": {
            "width": frame.get("width"),
            "height": frame.get("height"),
            "sha256": frame.get("sha256"),
            "world_region_nonblack_pixels": frame.get(
                "world_region_nonblack_pixels"
            ),
            "world_region_bright_pixels": frame.get("world_region_bright_pixels"),
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "ordinary-geometry-boundary-verification.json"
    )
    output.write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
