#!/usr/bin/env python3
"""Stage the owner-only WP-926 WorldLit point-light primary probe."""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

import stage_owned_goty_single_player_world_diagnostic_directional_diffuse_rpcs3_wp925 as stage_wp925


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = stage_wp925.DEFAULT_SOURCE_STAGE
DEFAULT_EBOOT = ROOT / (
    "artifacts/diagnostics/wp926-single-player-world-diagnostic-"
    "point-light-primary-runtime/EBOOT.BIN"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp926-owned-goty-single-player-world-diagnostic-"
    "point-light-primary-rpcs3"
)
DEFAULT_PROFILE = stage_wp925.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp925.DEFAULT_REFERENCE_AUDIT
EBOOT_SHA256 = "3deb59ce99962b517ec6af83d8c0a94c9b339f44aed7d942707e70a0683821a1"
SENTINELS = {
    **stage_wp925.SENTINELS,
    Path("USRDIR/openmw/wp926-single-player-world-diagnostic-point-light-primary.enabled"):
        b"schema=1 vertex=world_point_light_primary_vertex_color fragment=ui_textured "
        b"input_indices=0,1,2,3 signature_match=1 "
        b"outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1 "
        b"global_ambient=0,0,0 material_ambient=1,1,1 "
        b"material_emission=0,0,1 emissive_mult=1 material_diffuse=1,1,1 "
        b"point_light_count=2 light_diffuse0=0,0,0 light_position1=0,0,1 "
        b"light_ambient1=0,1,0 light_diffuse1=1,0,0 "
        b"light_attenuation1=1,0,0,100 index1_active=1 indices2_7_active=0 "
        b"loop=literal_indices_1_7 active=saturate(pointLightCount-index) "
        b"point_dot_min_gt=0.94 influence=1 "
        b"expression=pointDiffuse+pointAmbient+materialEmission*emissiveMult "
        b"expected=white input=white varying=COLOR0 texture=white\n",
}
CONFIG_MARKER = "# WP-926 owner-only WorldLit point-light primary RPCS3 probe."
CONFIG_SUFFIX = stage_wp925.CONFIG_SUFFIX.replace(
    stage_wp925.CONFIG_MARKER, CONFIG_MARKER
).replace("OpenMW PS3 WP925", "OpenMW PS3 WP926")


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = source_stage.resolve(strict=True)
    eboot = eboot.resolve(strict=True)
    data_root = data_root.resolve(strict=True)
    wp924 = stage_wp925.stage_wp924
    wp923 = wp924.stage_wp923
    wp922 = wp923.stage_wp922
    wp921 = wp922.stage_wp921
    wp920 = wp921.stage_wp920
    wp919 = wp920.stage_wp919
    wp918 = wp919.stage_wp918
    wp917 = wp918.stage_wp917
    wp916 = wp917.stage_wp916
    wp915 = wp916.stage_wp915
    wp914 = wp915.stage_wp914
    wp913 = wp914.stage_wp913
    wp912 = wp913.stage_wp912
    wp911 = wp912.stage_wp911
    wp910 = wp911.stage_wp910
    wp895 = wp910.stage_wp895
    wp860 = wp910.stage_wp860
    wp770 = wp910.stage_wp770
    output_root = wp770.validate_output_root(output_root)
    source_entries = wp895.validate_source(source_stage)
    if not eboot.is_file() or wp910.sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-926 requires the exact point-light-primary EBOOT")
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() and not force:
        raise FileExistsError(f"WP-926 output already exists: {output_root}")
    for path in (building, output_root if force else None):
        if path is not None and path.exists():
            wp860._remove_output_tree(path)
    building.mkdir(parents=True)
    free_source = building / "free-source"
    try:
        source_files = wp895.create_free_source(
            source_stage, source_entries, eboot, free_source, True
        )
        expected_source_files = wp895.EXPECTED_SOURCE_FILES + 1
        if source_files != expected_source_files:
            raise AssertionError(f"WP-926 free-source count drifted: {source_files}")
        outputs = [
            "POSITION", "TEXCOORD0", "TEXCOORD1", "TEXCOORD2",
            "TEXCOORD3", "TEXCOORD4", "COLOR0", "COLOR1",
        ]
        metadata = {
            "expected_session_mode": "SinglePlayer",
            "single_player_selection_sentinel": True,
            "single_player_owner_world_framebuffer_ab_required": True,
            "single_player_diagnostic_point_light_primary_required": True,
            "known_native_triangle_required": True,
            "known_white_vertex_color_required": True,
            "world_position_transform_required": True,
            "exact_worldlit_input_signature_required": True,
            "complete_worldlit_output_signature_required": outputs,
            "view_position_output_required": True,
            "shadow_coordinate_output_count_required": 3,
            "shadow_coordinate_space_required": "view",
            "secondary_color_output_required": True,
            "global_ambient_constant_required": [0.0, 0.0, 0.0],
            "material_ambient_constant_required": [1.0, 1.0, 1.0, 1.0],
            "material_diffuse_constant_required": [1.0, 1.0, 1.0, 1.0],
            "material_emission_constant_required": [0.0, 0.0, 1.0, 1.0],
            "emissive_multiplier_constant_required": 1.0,
            "point_light_count_required": 2,
            "directional_light_diffuse0_required": [0.0, 0.0, 0.0, 1.0],
            "point_light_position1_required": [0.0, 0.0, 1.0, 1.0],
            "point_light_ambient1_required": [0.0, 1.0, 0.0, 1.0],
            "point_light_diffuse1_required": [1.0, 0.0, 0.0, 1.0],
            "point_light_attenuation1_required": [1.0, 0.0, 0.0, 100.0],
            "point_light_index1_active_required": True,
            "point_light_indices2_through_7_inactive_required": True,
            "point_light_dot_minimum_required": 0.94,
            "point_light_influence_required": 1.0,
            "channel_separated_expected_color": [1.0, 1.0, 1.0, 1.0],
            "worldlit_reflected_input_indices_required": [0, 1, 2, 3],
            "worldlit_point_light_register_upload_required": True,
            "normal_transform_and_normalization_required": True,
            "point_light_delta_distance_direction_required": True,
            "point_light_attenuation_arithmetic_required": True,
            "bounded_point_light_loop_required": True,
            "bounded_point_light_loop_implementation": (
                "literal_indices_1_7_predicated_by_saturated_count_delta"
            ),
            "normal_input_required": True,
            "vertex_color_input_required": True,
            "world_lit_vertex_shader_required": False,
            "world_lit_fragment_shader_required": False,
            "ui_textured_fragment_required": True,
            "diagnostic_white_texture_required": True,
            "same_native_world_target_required": True,
            "tes3mp_selected": False,
            "ordinary_world_lit_visibility_claimed": False,
            "physical_hardware_target": False,
        }
        staged = wp860.build_stage(
            free_source / "stage",
            building / "payload",
            data_root,
            profile_path,
            reference_audit_path,
            False,
            config_suffix=CONFIG_SUFFIX,
            config_marker=CONFIG_MARKER,
            settings_profile=wp910.stage_wp870.PS3_SOUND_FLOOR_SETTINGS,
            work_package="WP-926",
            purpose="owner-only GOTY WorldLit point-light primary probe",
            source_work_package="WP-926 point-light primary diagnostic runtime",
            expected_eboot_sha256=EBOOT_SHA256,
            sound_enabled=True,
            sound_disable_scope=None,
            disable_idle_vanity=True,
            additional_sentinel_files=SENTINELS,
            expected_source_files=expected_source_files,
            expected_free_stage_files=wp860.EXPECTED_FREE_STAGE_FILES + 1,
            result_metadata=metadata,
        )
        payload_root = building / "payload"
        for child in tuple(payload_root.iterdir()):
            os.replace(child, building / child.name)
        payload_root.rmdir()
        shutil.rmtree(free_source)
        manifest_entries = wp770.parse_manifest(building / "PAYLOAD-SHA256SUMS")
        if any(
            relative.suffix.casefold()
            in {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
            for _, relative in manifest_entries
        ):
            raise AssertionError("WP-926 payload manifest contains game content")
        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-926",
            "purpose": "owner-GOTY WorldLit point-light primary probe",
            "source_work_package": "WP-889 v1.69 free runtime",
            "source_manifest_files": wp895.EXPECTED_SOURCE_FILES,
            "source_eboot_sha256": wp895.SOURCE_EBOOT_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": staged["eboot_bytes"],
            "stage": "stage",
            "stage_files": staged["free_stage_files"],
            "payload_manifest_sha256": wp910.sha256_file(
                building / "PAYLOAD-SHA256SUMS"
            ),
            "owner_content_profile": profile_path.name,
            "owner_content_reference_audit": reference_audit_path.name,
            "owner_content_linked_not_copied": True,
            "owner_source_paths_included": False,
            "payload_manifest_excludes_game_content": True,
            "contains_bethesda_content_at_runtime": True,
            "distributable": False,
            "rpcs3_only": True,
            "physical_hardware_target": False,
            **metadata,
            "owned_content_tree_sha256": staged["owned_content"]["tree_sha256"],
        }
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        os.replace(building, output_root)
        return result
    except BaseException:
        if building.exists():
            wp860._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    print(json.dumps(build_stage(
        args.source_stage,
        args.eboot,
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    ), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
