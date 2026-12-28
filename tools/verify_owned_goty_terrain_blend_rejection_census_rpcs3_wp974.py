#!/usr/bin/env python3
"""Verify the WP974 bounded terrain-blend rejection census."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp974-terrain-blend-rejection-census-rpcs3-0002"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp974-owned-goty-terrain-blend-rejection-census-rpcs3-v3/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp974-terrain-blend-rejection-census-nativepack-v3/"
    "openmw-wp974-terrain-blend-rejection-census-linked.elf"
)
KNOWN_PROGRAM_SHA256 = (
    "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8"
)
FOLLOW_ON_PROGRAM_SHA256 = (
    "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7"
)
EXPECTED_EBOOT_SHA256 = (
    "9824bcf39cebffb06e6af148f1c0b15d2e445eb59acc9f8853e8338b4134f69d"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "a00a8eabcd666933874f204013a62b615debdbb14cf3538f348dada5bc1b17ac"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "105d7c1b8ce93a5bf0c8262c5eddbbba99a9c27c9df7620df13d165ab8c74e75"
)
EXPECTED_TRACE_SHA256 = (
    "e9db95cc0c4d4191a569f50a1148f94c7e955b2b1fedf1ef19daab5215803ca5"
)
EXPECTED_TTY_SHA256 = (
    "d2b96790445c3d9e89aba17f63b0c0742dd6a7bdf6068412bb219070e2a99e1b"
)
EXPECTED_FRAME_SHA256 = (
    "80e6bc1e8f36657fd85dae0ef68481dddaa66c15db0c644f8290e4ff2beb2443"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
BRIDGE_MARKER = "OPENMW_PS3_WP974_TERRAIN_BLEND_BRIDGE_REJECTION"
PROGRAM_MARKER = "OPENMW_PS3_WP974_TERRAIN_BLEND_PROGRAM_REJECTION"
BASE_MATRIX = (
    "0x40800000,0x00000000,0x00000000,0x00000000,"
    "0x00000000,0x40800000,0x00000000,0x00000000,"
    "0x00000000,0x00000000,0x3f800000,0x00000000,"
    "0x00000000,0x00000000,0x00000000,0x3f800000"
)
BLEND_MATRIX = (
    "0x3f4ccccd,0x00000000,0x00000000,0x3e199999,"
    "0x00000000,0x3f4ccccd,0x00000000,0x3d4ccccb,"
    "0x00000000,0x00000000,0x3f800000,0x00000000,"
    "0x00000000,0x00000000,0x00000000,0x3f800000"
)
MATERIAL = {
    "material_present": "1",
    "material_ambient": "0x3e4ccccd,0x3e4ccccd,0x3e4ccccd,0x3f800000",
    "material_diffuse": "0x3f4ccccd,0x3f4ccccd,0x3f4ccccd,0x3f800000",
    "material_emission": "0x00000000,0x00000000,0x00000000,0x3f800000",
    "material_specular": "0x00000000,0x00000000,0x00000000,0x3f800000",
    "material_shininess": "0x00000000",
}


def records(text: str, marker: str) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for line in text.splitlines():
        if not line.startswith(marker + " "):
            continue
        result.append(dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line)))
    return result


def marker(text: str, name: str) -> dict[str, str]:
    found = records(text, name)
    return found[-1] if found else {}


def exact_common_state(record: dict[str, str]) -> bool:
    return (
        record.get("schema") == "1"
        and record.get("submitted") == "0"
        and record.get("shader_count") == "4"
        and record.get("active_units") == "0x3"
        and record.get("texture0_role") == "diffuse"
        and record.get("texture0_width") == "256"
        and record.get("texture0_height") == "256"
        and record.get("texture1_role") == "blend_map"
        and record.get("texture1_width") == "10"
        and record.get("texture1_height") == "10"
        and record.get("depth_test") == "1"
        and record.get("depth_write") == "1"
        and record.get("texture0_matrix") == BASE_MATRIX
        and record.get("texture1_matrix") == BLEND_MATRIX
        and all(record.get(key) == value for key, value in MATERIAL.items())
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    trace_path = args.evidence / "terrain-blend-rejection-census.txt"
    tty_path = args.evidence / "TTY.log"
    frame_path = args.evidence / "guest-door-transition-frame.ppm"
    trace_bytes = trace_path.read_bytes()
    tty_bytes = tty_path.read_bytes()
    linked_elf_bytes = args.linked_elf.read_bytes()
    trace = trace_bytes.decode("utf-8", errors="strict")
    tty = tty_bytes.decode("utf-8", errors="replace")
    bridge = records(trace, BRIDGE_MARKER)
    program = records(trace, PROGRAM_MARKER)
    all_records = bridge + program
    bridge_hashes = collections.Counter(
        record.get("program_sha256", "") for record in bridge
    )
    semantic_keys = {
        (
            record.get("mesh"),
            record.get("texture0"),
            record.get("texture1"),
            record.get("program_sha256"),
        )
        for record in all_records
    }
    terrain = marker(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE")
    native = marker(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_NATIVE")
    environment = marker(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS")
    result = json.loads((args.evidence / "result.json").read_text(encoding="utf-8"))
    frame = json.loads(
        (args.evidence / "door-transition-frame-verification.json").read_text(
            encoding="utf-8"
        )
    )
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    imports = inspect_linked_elf(args.linked_elf)

    checks = {
        "bounded_record_counts_exact": len(bridge) == 17
        and len(program) == 1
        and len(all_records) == 18,
        "ordinals_contiguous": [int(record["ordinal"]) for record in bridge]
        == list(range(1, 18))
        and [int(record["ordinal"]) for record in program] == [1],
        "semantic_records_unique": len(semantic_keys) == 18,
        "zero_diagnostic_submissions": all(
            record.get("submitted") == "0" for record in all_records
        ),
        "common_texture_material_matrix_state_exact": all(
            exact_common_state(record) for record in all_records
        ),
        "bridge_blend_depth_state_exact": all(
            record.get("reason") == "blending_enabled"
            and record.get("blend_enabled") == "1"
            and record.get("blend_source") == "770"
            and record.get("blend_destination") == "1"
            and record.get("depth_function") == "514"
            for record in bridge
        ),
        "bridge_shader_distribution_exact": bridge_hashes
        == collections.Counter(
            {FOLLOW_ON_PROGRAM_SHA256: 15, KNOWN_PROGRAM_SHA256: 2}
        )
        and sum(
            record.get("program_status") == "8"
            and record.get("selected_id") == "255"
            and record.get("selected_name") == "none"
            for record in bridge
        )
        == 15
        and sum(
            record.get("program_status") == "0"
            and record.get("selected_id") == "7"
            and record.get("selected_name") == "terrain_blend"
            for record in bridge
        )
        == 2,
        "finite_mapper_rejection_exact": len(program) == 1
        and program[0].get("reason") == "finite_mapper"
        and program[0].get("program_status") == "8"
        and program[0].get("program_sha256") == FOLLOW_ON_PROGRAM_SHA256
        and program[0].get("selected_id") == "255"
        and program[0].get("selected_name") == "none"
        and program[0].get("blend_mode") == "3"
        and program[0].get("depth_compare") == "4",
        "accepted_terrain_paths_unchanged": terrain.get("leaves") == "33"
        and terrain.get("bridge_rejected") == "17"
        and terrain.get("emitted") == "16"
        and terrain.get("resource_visited") == "15"
        and terrain.get("resource_submitted") == "15"
        and terrain.get("base_submitted") == "16"
        and native.get("program") == "terrain_blend"
        and environment.get("terrain_base_submitted") == "16"
        and environment.get("terrain_blend_submitted") == "15",
        "ordinary_door_route_passed": bool(result.get("wp961_gate_passed"))
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws", 0) >= 18,
        "frame_valid": bool(frame.get("passed"))
        and frame.get("width") == 1280
        and frame.get("height") == 720
        and frame.get("sha256") == EXPECTED_FRAME_SHA256
        and hashlib.sha256(frame_path.read_bytes()).hexdigest()
        == EXPECTED_FRAME_SHA256
        and frame.get("world_region_nonblack_pixels", 0) > 0,
        "no_runtime_failure": result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and "std::bad_alloc" not in tty
        and "OPENMW_PS3_FATAL" not in tty
        and "CELL_ENOMEM" not in tty,
        "stage_exact": stage.get("work_package") == "WP-974"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("terrain_blend_expected_bridge_rejections") == 17
        and stage.get("terrain_blend_expected_program_rejections") == 1
        and stage.get("terrain_blend_census_diagnostic_submissions") == 0
        and not bool(stage.get("terrain_blend_census_release_default"))
        and not bool(stage.get("physical_ps3_evidence")),
        "evidence_hashes_exact": hashlib.sha256(trace_bytes).hexdigest()
        == EXPECTED_TRACE_SHA256
        and hashlib.sha256(tty_bytes).hexdigest() == EXPECTED_TTY_SHA256,
        "linked_elf_exact": hashlib.sha256(linked_elf_bytes).hexdigest()
        == EXPECTED_LINKED_ELF_SHA256
        and bool(imports["passed"])
        and imports["osabi"] == 0x66
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS
        and imports["import_count_total"] == 640,
    }
    verification = {
        "schema_version": 1,
        "work_package": "WP-974",
        "passed": all(checks.values()),
        "checks": checks,
        "bridge_rejection_records": len(bridge),
        "finite_mapper_rejection_records": len(program),
        "diagnostic_submissions": 0,
        "bridge_program_sha256_counts": dict(bridge_hashes),
        "finite_mapper_program_sha256": FOLLOW_ON_PROGRAM_SHA256,
        "shared_exact_state": {
            "active_texture_units": "0x3",
            "diffuse_texture": "unit0 256x256",
            "blend_map": "unit1 10x10",
            "blend": "src_alpha/one",
            "depth": "equal write-enabled",
            "texture0_matrix": BASE_MATRIX,
            "texture1_matrix": BLEND_MATRIX,
            **MATERIAL,
        },
        "accepted_terrain_base_submissions": 16,
        "accepted_terrain_blend_submissions": 15,
        "next_exact_permutation": {
            "work_package": "WP-975",
            "program_sha256": FOLLOW_ON_PROGRAM_SHA256,
            "observed_records": 16,
            "bridge_rejected_records": 15,
            "finite_mapper_rejected_records": 1,
            "gate": (
                "map only this captured hash to TerrainBlend, preserve the 17 "
                "bridge rejections, and require 16 exact blend submissions"
            ),
        },
        "frame_sha256": EXPECTED_FRAME_SHA256,
        "trace_sha256": EXPECTED_TRACE_SHA256,
        "tty_sha256": EXPECTED_TTY_SHA256,
        "linked_elf_imports": imports,
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "terrain-blend-rejection-census-verification.json"
    )
    output.write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
