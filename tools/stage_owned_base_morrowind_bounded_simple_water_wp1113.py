#!/usr/bin/env python3
"""Stage bounded simple water over the retained base-Morrowind terrain ring."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_base_morrowind_bounded_terrain_ring_wp1112 as base
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1113-owned-base-morrowind-bounded-simple-water-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1113-bounded-simple-water-nativepack-v1"
RAW_SHA256 = "06854a44dd6eead3681f8406f5afc911a8c3acff1e50a2de5b58924c90f0733c"
LINKED_SHA256 = "f256ff6a93039181312a728e6d4bcfc217463092162c5c3432adf7aa5d2b5fbd"
EBOOT_SHA256 = "c93dfb15b503f4e0977d3154cf3ec90a18dc8f97ba1a2a4a6718879029dd8f81"
LINKED_ELF_NAME = "openmw-wp1113-linked.elf"


def build_stage(output_root: Path, data_root: Path, profile: Path,
                reference_audit: Path, force: bool) -> dict[str, object]:
    base.NATIVEPACK_ROOT = NATIVEPACK_ROOT
    base.RAW_SHA256 = RAW_SHA256
    base.LINKED_SHA256 = LINKED_SHA256
    base.EBOOT_SHA256 = EBOOT_SHA256
    base.LINKED_ELF_NAME = LINKED_ELF_NAME
    result = base.build_stage(output_root, data_root, profile, reference_audit, force)
    for key in (
        "wp1112_raw_openmw_sha256", "wp1112_linked_elf_sha256",
        "wp1112_eboot_sha256",
    ):
        result.pop(key, None)
    result.update({
        "work_package": "WP-1113",
        "purpose": "Render a bounded, native-compatible simple water surface while preserving the 3x3 exterior terrain ring",
        "bounded_simple_water_release_default": True,
        "simple_water_shader_enabled": False,
        "water_reflection_enabled": False,
        "water_refraction_enabled": False,
        "water_ripples_enabled": False,
        "water_geometry_primitive": "triangles",
        "water_geometry_vertices": 6400,
        "water_geometry_indices": 9600,
        "water_normals_binding": "per_vertex",
        "water_draw_callback_removed": True,
        "water_native_render_bin": "OpenMWPS3WorldBin",
        "water_native_blend_mode": "alpha",
        "water_native_depth_write": False,
        "bounded_terrain_ring_preserved": True,
        "correct_water_rendering_claimed": False,
        "correct_broad_world_rendering_claimed": False,
        "full_exterior_streaming_claimed": False,
        "wp1113_raw_openmw_sha256": RAW_SHA256,
        "wp1113_linked_elf_sha256": LINKED_SHA256,
        "wp1113_eboot_sha256": EBOOT_SHA256,
        "raw_openmw_sha256": RAW_SHA256,
        "eboot_sha256": EBOOT_SHA256,
    })
    (output_root / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root.resolve()
    result = build_stage(output_root, args.data_root, args.profile,
                         args.reference_audit, args.force)
    print(
        f"WP1113_STAGE_COMPLETE output={output_root} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
