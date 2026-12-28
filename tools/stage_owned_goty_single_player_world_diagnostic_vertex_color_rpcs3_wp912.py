#!/usr/bin/env python3
"""Stage the owner-only WP-912 vertex-COLOR0 input RPCS3 A/B."""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

import stage_owned_goty_single_player_world_diagnostic_color0_rpcs3_wp911 as stage_wp911


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = stage_wp911.DEFAULT_SOURCE_STAGE
DEFAULT_EBOOT = ROOT / (
    "artifacts/diagnostics/wp912-single-player-world-diagnostic-vertex-color-runtime/EBOOT.BIN"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp912-owned-goty-single-player-world-diagnostic-vertex-color-rpcs3"
)
DEFAULT_PROFILE = stage_wp911.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp911.DEFAULT_REFERENCE_AUDIT
EBOOT_SHA256 = "4b74e92bd0a197e75b9f491ab7d18713bedad1d23e767aa1fee12c1e1fa1b179"
SENTINELS = {
    **stage_wp911.SENTINELS,
    Path("USRDIR/openmw/wp912-single-player-world-diagnostic-vertex-color.enabled"):
        b"schema=1 vertex=world_position_vertex_color fragment=ui_textured "
        b"input=white output_mask=magenta varying=COLOR0 texture=white\n",
}
CONFIG_MARKER = "# WP-912 owner-only vertex-COLOR0 input diagnostic RPCS3 A/B."
CONFIG_SUFFIX = (
    stage_wp911.CONFIG_SUFFIX.replace(stage_wp911.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP911", "OpenMW PS3 WP912")
)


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
    output_root = stage_wp911.stage_wp910.stage_wp770.validate_output_root(output_root)
    source_entries = stage_wp911.stage_wp910.stage_wp895.validate_source(source_stage)
    if not eboot.is_file() or stage_wp911.stage_wp910.sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-912 requires the exact vertex-COLOR0 diagnostic EBOOT")

    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() and not force:
        raise FileExistsError(f"WP-912 output already exists: {output_root}")
    for path in (building, output_root if force else None):
        if path is not None and path.exists():
            stage_wp911.stage_wp910.stage_wp860._remove_output_tree(path)
    building.mkdir(parents=True)
    free_source = building / "free-source"
    try:
        source_files = stage_wp911.stage_wp910.stage_wp895.create_free_source(
            source_stage, source_entries, eboot, free_source, True
        )
        expected_source_files = (
            stage_wp911.stage_wp910.stage_wp895.EXPECTED_SOURCE_FILES + 1
        )
        if source_files != expected_source_files:
            raise AssertionError(f"WP-912 free-source count drifted: {source_files}")
        staged = stage_wp911.stage_wp910.stage_wp860.build_stage(
            free_source / "stage",
            building / "payload",
            data_root,
            profile_path,
            reference_audit_path,
            False,
            config_suffix=CONFIG_SUFFIX,
            config_marker=CONFIG_MARKER,
            settings_profile=
                stage_wp911.stage_wp910.stage_wp870.PS3_SOUND_FLOOR_SETTINGS,
            work_package="WP-912",
            purpose=(
                "owner-only GOTY single-player vertex-COLOR0 input "
                "present versus suppressed framebuffer isolation"
            ),
            source_work_package="WP-912 vertex-COLOR0 diagnostic runtime",
            expected_eboot_sha256=EBOOT_SHA256,
            sound_enabled=True,
            sound_disable_scope=None,
            disable_idle_vanity=True,
            additional_sentinel_files=SENTINELS,
            expected_source_files=expected_source_files,
            expected_free_stage_files=
                stage_wp911.stage_wp910.stage_wp860.EXPECTED_FREE_STAGE_FILES + 1,
            result_metadata={
                "expected_session_mode": "SinglePlayer",
                "single_player_selection_sentinel": True,
                "single_player_owner_world_framebuffer_ab_required": True,
                "single_player_diagnostic_vertex_color_required": True,
                "known_native_triangle_required": True,
                "known_white_vertex_color_required": True,
                "world_position_transform_required": True,
                "vertex_color_input_required": True,
                "magenta_output_mask_required": True,
                "world_lit_vertex_shader_required": False,
                "world_lit_fragment_shader_required": False,
                "ui_textured_fragment_required": True,
                "diagnostic_white_texture_required": True,
                "same_native_world_target_required": True,
                "tes3mp_selected": False,
                "ordinary_world_lit_visibility_claimed": False,
                "optional_vanilla_plus_stack_present": False,
                "certified_vanilla_plus_profile": False,
            },
        )
        payload_root = building / "payload"
        for child in tuple(payload_root.iterdir()):
            os.replace(child, building / child.name)
        payload_root.rmdir()
        shutil.rmtree(free_source)
        manifest_entries = stage_wp911.stage_wp910.stage_wp770.parse_manifest(
            building / "PAYLOAD-SHA256SUMS"
        )
        content_extensions = {
            ".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"
        }
        if any(
            relative.suffix.casefold() in content_extensions
            for _, relative in manifest_entries
        ):
            raise AssertionError("WP-912 payload manifest contains game content")
        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-912",
            "purpose": "owner-GOTY single-player vertex-COLOR0 input A/B",
            "source_work_package": "WP-889 v1.69 free runtime",
            "source_manifest_files":
                stage_wp911.stage_wp910.stage_wp895.EXPECTED_SOURCE_FILES,
            "source_eboot_sha256":
                stage_wp911.stage_wp910.stage_wp895.SOURCE_EBOOT_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": staged["eboot_bytes"],
            "stage": "stage",
            "stage_files": staged["free_stage_files"],
            "payload_manifest_sha256": stage_wp911.stage_wp910.sha256_file(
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
            "expected_session_mode": "SinglePlayer",
            "single_player_selection_sentinel": True,
            "single_player_owner_world_framebuffer_ab_required": True,
            "single_player_diagnostic_vertex_color_required": True,
            "known_native_triangle_required": True,
            "known_white_vertex_color_required": True,
            "world_position_transform_required": True,
            "vertex_color_input_required": True,
            "magenta_output_mask_required": True,
            "world_lit_vertex_shader_required": False,
            "world_lit_fragment_shader_required": False,
            "ui_textured_fragment_required": True,
            "diagnostic_white_texture_required": True,
            "same_native_world_target_required": True,
            "ordinary_world_lit_visibility_claimed": False,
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
            stage_wp911.stage_wp910.stage_wp860._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage, args.eboot, args.output_root, args.data_root,
        args.profile, args.reference_audit, args.force
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
