#!/usr/bin/env python3
"""Verify the WP975 exact terrain-blend writeNormals alias gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp975-terrain-blend-write-normals-rpcs3-0001"
)
DEFAULT_BASELINE_FRAME = (
    ROOT
    / "reports/runtime/wp974-terrain-blend-rejection-census-rpcs3-0002/"
    "guest-door-transition-frame.ppm"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp975-owned-goty-terrain-blend-write-normals-rpcs3-v1/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp975-terrain-blend-write-normals-nativepack-v1/"
    "openmw-wp975-terrain-blend-write-normals-linked.elf"
)
ALIAS_SHA256 = (
    "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7"
)
EXPECTED_EBOOT_SHA256 = (
    "a0b2c39701eea25aa4f8647148a409de30f2d356470eddc9c6db645650f5b490"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "44f61a8dc41ef95f6d7c05c3d797c1116030d6b2e63073dce80b33670b9d15a1"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "2b7f6c99e1dd027e587e19c15e5d0b87d475e41b0668b9b20c30ba8b18abdca6"
)
EXPECTED_TTY_SHA256 = (
    "398774b049adedaea064bceb533ac4176e0cccb9efc3a1af9ca5c396ee6be6a7"
)
EXPECTED_FRAME_SHA256 = (
    "d3266f6d43ab4956a50857ade9f38d48d888f344a96c11d185b60c0f14ce86c5"
)
EXPECTED_BASELINE_FRAME_SHA256 = (
    "80e6bc1e8f36657fd85dae0ef68481dddaa66c15db0c644f8290e4ff2beb2443"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]


def marker(text: str, name: str) -> dict[str, str]:
    found: list[dict[str, str]] = []
    for line in text.splitlines():
        if line.startswith(name + " "):
            found.append(dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line)))
    return found[-1] if found else {}


def ppm_payload(data: bytes) -> bytes:
    header_end = data.find(b"\n255\n")
    if header_end < 0:
        raise ValueError("unsupported PPM header")
    return data[header_end + len(b"\n255\n") :]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--baseline-frame", type=Path, default=DEFAULT_BASELINE_FRAME)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    tty_path = args.evidence / "TTY.log"
    frame_path = args.evidence / "guest-door-transition-frame.ppm"
    tty_bytes = tty_path.read_bytes()
    frame_bytes = frame_path.read_bytes()
    baseline_frame_bytes = args.baseline_frame.read_bytes()
    linked_elf_bytes = args.linked_elf.read_bytes()
    tty = tty_bytes.decode("utf-8", errors="replace")
    result = json.loads((args.evidence / "result.json").read_text(encoding="utf-8"))
    frame = json.loads(
        (args.evidence / "door-transition-frame-verification.json").read_text(
            encoding="utf-8"
        )
    )
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    imports = inspect_linked_elf(args.linked_elf)
    environment = marker(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS")
    terrain = marker(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE")
    alias = marker(tty, "OPENMW_PS3_WP975_TERRAIN_BLEND_WRITE_NORMALS")

    current_pixels = ppm_payload(frame_bytes)
    baseline_pixels = ppm_payload(baseline_frame_bytes)
    channel_deltas = [
        abs(current - baseline)
        for current, baseline in zip(current_pixels, baseline_pixels)
    ]
    different_pixels = sum(
        current_pixels[offset : offset + 3]
        != baseline_pixels[offset : offset + 3]
        for offset in range(0, len(current_pixels), 3)
    )
    current_dark = [
        sum(current_pixels[offset : offset + 3]) < 320
        for offset in range(0, len(current_pixels), 3)
    ]
    baseline_dark = [
        sum(baseline_pixels[offset : offset + 3]) < 320
        for offset in range(0, len(baseline_pixels), 3)
    ]

    catalog = (ROOT / "platform/ps3/shader_pack/ShaderPermutationCatalog.hpp").read_text(
        encoding="utf-8"
    )
    material = (ROOT / "upstream/openmw/components/terrain/material.cpp").read_text(
        encoding="utf-8"
    )
    fragment = (
        ROOT / "upstream/openmw/files/shaders/compatibility/terrain.frag"
    ).read_text(encoding="utf-8")

    checks = {
        "write_normals_marker_exact": alias.get("schema") == "1"
        and alias.get("program") == "terrain_blend"
        and alias.get("alias_sha") == ALIAS_SHA256
        and alias.get("write_normals") == "1"
        and alias.get("color_path_equivalent") == "1"
        and alias.get("normal_mrt_published") == "0"
        and alias.get("leaves") == "33"
        and alias.get("bridge_rejected") == "17"
        and alias.get("emitted") == "16"
        and alias.get("program_rejected") == "0"
        and alias.get("resource_visited") == "16"
        and alias.get("resource_submitted") == "16"
        and alias.get("base_submitted") == "16"
        and alias.get("last_resource") == "0",
        "accepted_terrain_paths_exact": terrain.get("schema") == "1"
        and terrain.get("leaves") == "33"
        and terrain.get("bridge_rejected") == "17"
        and terrain.get("emitted") == "16"
        and terrain.get("program") == "terrain_blend"
        and terrain.get("resource_visited") == "16"
        and terrain.get("resource_submitted") == "16"
        and terrain.get("base_submitted") == "16"
        and terrain.get("last_resource") == "0"
        and environment.get("terrain_base_leaves") == "16"
        and environment.get("terrain_base_rejected") == "0"
        and environment.get("terrain_base_emitted") == "16"
        and environment.get("terrain_base_resource_visited") == "16"
        and environment.get("terrain_base_submitted") == "16"
        and environment.get("terrain_blend_leaves") == "33"
        and environment.get("terrain_blend_rejected") == "17"
        and environment.get("terrain_blend_emitted") == "16"
        and environment.get("terrain_blend_resource_visited") == "16"
        and environment.get("terrain_blend_submitted") == "16",
        "ordinary_door_route_passed": bool(result.get("wp961_gate_passed"))
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws", 0) >= 18,
        "no_runtime_failure": result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and "std::bad_alloc" not in tty
        and "OPENMW_PS3_FATAL" not in tty
        and "CELL_ENOMEM" not in tty,
        "frame_valid": bool(frame.get("passed"))
        and frame.get("width") == 1280
        and frame.get("height") == 720
        and frame.get("sha256") == EXPECTED_FRAME_SHA256
        and hashlib.sha256(frame_bytes).hexdigest() == EXPECTED_FRAME_SHA256
        and frame.get("world_region_nonblack_pixels", 0) > 0,
        "frame_change_bounded": hashlib.sha256(baseline_frame_bytes).hexdigest()
        == EXPECTED_BASELINE_FRAME_SHA256
        and len(current_pixels) == len(baseline_pixels) == 1280 * 720 * 3
        and different_pixels == 438
        and max(channel_deltas) == 1
        and sum(current_dark) == sum(baseline_dark) == 659072
        and current_dark == baseline_dark,
        "stage_exact": stage.get("work_package") == "WP-975"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("terrain_blend_write_normals_alias_sha256") == ALIAS_SHA256
        and bool(stage.get("terrain_blend_write_normals"))
        and bool(stage.get("terrain_blend_write_normals_color_path_equivalent"))
        and not bool(stage.get("terrain_blend_normal_mrt_published"))
        and stage.get("terrain_blend_expected_bridge_rejections") == 17
        and stage.get("terrain_blend_expected_program_rejections") == 0
        and stage.get("terrain_blend_expected_resource_submissions") == 16
        and stage.get("terrain_blend_expected_rsx_submissions") == 16
        and not bool(stage.get("terrain_blend_write_normals_release_default"))
        and not bool(stage.get("physical_hardware_target"))
        and not bool(stage.get("physical_ps3_evidence")),
        "static_shader_semantics_exact": ALIAS_SHA256 in catalog
        and 'ProgramId::TerrainBlend, "terrain_blend_write_normals"' in catalog
        and 'defineMap["writeNormals"] = (it == layers.end() - 1) ? "1" : "0";'
        in material
        and "#if !@disableNormals && @writeNormals" in fragment
        and "gl_FragData[1].xyz = viewNormal * 0.5 + 0.5;" in fragment
        and "gl_FragData[0] = applyFogAtDist" in fragment,
        "evidence_hash_exact": hashlib.sha256(tty_bytes).hexdigest()
        == EXPECTED_TTY_SHA256,
        "linked_elf_exact": hashlib.sha256(linked_elf_bytes).hexdigest()
        == EXPECTED_LINKED_ELF_SHA256
        and bool(imports["passed"])
        and imports["osabi"] == 0x66
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS
        and imports["import_count_total"] == 640,
    }
    verification = {
        "schema_version": 1,
        "work_package": "WP-975",
        "passed": all(checks.values()),
        "checks": checks,
        "program_sha256": ALIAS_SHA256,
        "write_normals": True,
        "color_path_equivalent": True,
        "normal_mrt_published": False,
        "terrain_base_submissions": 16,
        "terrain_blend_leaves": 33,
        "terrain_blend_bridge_rejections": 17,
        "terrain_blend_program_rejections": 0,
        "terrain_blend_submissions": 16,
        "frame_sha256": EXPECTED_FRAME_SHA256,
        "baseline_frame_sha256": EXPECTED_BASELINE_FRAME_SHA256,
        "frame_comparison": {
            "different_pixels": different_pixels,
            "max_channel_delta": max(channel_deltas),
            "dark_luma_threshold": 320,
            "baseline_dark_pixels": sum(baseline_dark),
            "current_dark_pixels": sum(current_dark),
            "dark_mask_changed_pixels": sum(
                current != baseline
                for current, baseline in zip(current_dark, baseline_dark)
            ),
        },
        "tty_sha256": EXPECTED_TTY_SHA256,
        "linked_elf_imports": imports,
        "next_gate": {
            "work_package": "WP-976",
            "scope": "expose only terrain blend layer ordinal two",
            "expected_bridge_rejections": 2,
            "expected_emitted_and_submitted": 31,
            "deeper_layers_remain_fail_closed": True,
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "terrain-blend-write-normals-verification.json"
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
