#!/usr/bin/env python3
"""Stage a same-EBOOT WP1120 natural-control/ground-cover pair."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_base_morrowind_natural_landmark_tier_wp1119 as stage_wp1119
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1120-distant-ground-cover-nativepack-v2"
DEFAULT_CONTROL_ROOT = ROOT / "artifacts/diagnostics/wp1120-owned-base-morrowind-natural-control-rpcs3-v2"
DEFAULT_REFINED_ROOT = ROOT / "artifacts/diagnostics/wp1120-owned-base-morrowind-ground-cover-tier-rpcs3-v2"
RAW_SHA256 = "fabae1d0545aeb90c4e093c3961eef3399fe0d73c0519250893af5fb86e001db"
LINKED_SHA256 = "a2378920685f78138212bf2b4d3d7ca0ba266878350254482a4490dbd9896864"
EBOOT_SHA256 = "411404fdc4c94c02c5479f2e457eeb68648e7f24644aed0a41514392eda434c5"


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
    mode: str,
) -> dict[str, object]:
    ground_cover = mode == "ground-cover"
    stage_wp1119.NATIVEPACK_ROOT = NATIVEPACK_ROOT
    stage_wp1119.RAW_SHA256 = RAW_SHA256
    stage_wp1119.LINKED_SHA256 = LINKED_SHA256
    stage_wp1119.EBOOT_SHA256 = EBOOT_SHA256
    stage_wp1119.STRUCTURE_SENTINEL_PAYLOAD = (
        b"WP-1120 enables distant structures and natural landmarks as the same-EBOOT control.\n"
    )
    stage_wp1119.NATURAL_SENTINEL_PAYLOAD = (
        b"WP-1120 adds only distant ground-cover statics and large Nordic rocks.\n"
    )
    inherited_mode = "natural-landmarks" if ground_cover else "structure-control"
    result = stage_wp1119.build_stage(
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        force,
        inherited_mode,
    )
    for key in (
        "distant_natural_landmark_mode",
        "distant_natural_landmark_enabled",
        "distant_structure_control_enabled",
        "wp1119_raw_openmw_sha256",
        "wp1119_linked_elf_sha256",
        "wp1119_eboot_sha256",
        "wp1119_v1_container_assumption_rejected",
        "natural_landmark_gap_closed",
        "only_payload_changes_from_wp1118",
    ):
        result.pop(key, None)
    result.update(
        {
            "work_package": "WP-1120",
            "purpose": "Test whether bounded distant ground-cover statics visibly improve the exterior without admitting containers, lights, furniture, clutter, or actors",
            "distant_ground_cover_mode": mode,
            "distant_ground_cover_enabled": ground_cover,
            "distant_natural_control_enabled": not ground_cover,
            "distant_resident_target": 160 if ground_cover else 152,
            "distant_far_memory_floor_bytes": 8 * 1024 * 1024 if ground_cover else 12 * 1024 * 1024,
            "natural_landmark_allowed_id_prefixes": ["flora_bc_tree_", "terrain_rock_"],
            "ground_cover_allowed_id_prefixes": [
                "ex_nord_rock_",
                "flora_bc_fern_",
                "flora_bc_grass_",
                "flora_bc_knee_",
            ],
            "natural_landmark_record_type": "STAT",
            "ground_cover_record_type": "STAT",
            "ground_cover_record_types_verified_from_owned_morrowind_esm": True,
            "ground_cover_container_mushrooms_excluded": True,
            "ground_cover_mushroom_light_excluded": True,
            "ground_cover_furniture_actors_excluded": True,
            "same_eboot_pair": True,
            "diagnostic_only": True,
            "production_behavior_changed": False,
            "wp1119_natural_result_preserved_as_control": True,
            "wp1120_raw_openmw_sha256": RAW_SHA256,
            "wp1120_linked_elf_sha256": LINKED_SHA256,
            "wp1120_eboot_sha256": EBOOT_SHA256,
            "raw_openmw_sha256": RAW_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "ps3_opd_size_hex": "0x280578",
            "unsafe_extra_function_descriptors": 0,
            "only_payload_changes_from_wp1119_control_source": [
                stage_wp1119.EBOOT_PATH.as_posix(),
                (
                    stage_wp1119.NATURAL_SENTINEL_PATH
                    if ground_cover
                    else stage_wp1119.STRUCTURE_SENTINEL_PATH
                ).as_posix(),
            ],
            "ground_cover_visual_gap_closed": False,
            "correct_broad_world_rendering_claimed": False,
            "full_exterior_streaming_claimed": False,
            "physical_hardware_target": False,
            "physical_ps3_evidence": False,
            "rpcs3_only": True,
        }
    )
    (output_root / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("natural-control", "ground-cover"), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or (
        DEFAULT_REFINED_ROOT if args.mode == "ground-cover" else DEFAULT_CONTROL_ROOT
    )
    result = build_stage(
        output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
        args.mode,
    )
    print(
        f"WP1120_STAGE_COMPLETE mode={args.mode} output={output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
