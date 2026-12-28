#!/usr/bin/env python3
"""Stage the WP1055 controller-only canonical race traversal diagnostic."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1054-owned-goty-canonical-name-commit-rpcs3-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1055-owned-goty-canonical-race-traversal-rpcs3-v27"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1055-canonical-race-nativepack-v27"
SOURCE_RESULT_SHA256 = (
    "63fc49e65c72f74e35834e982ea1b212717dfb947bebeda4b5d7542d2699d4ca"
)
SOURCE_MANIFEST_SHA256 = (
    "06006cbf9c71c779098ac33835354878038c3f52ebbf998e2dc1cdaeeadf5143"
)
SOURCE_EBOOT_SHA256 = (
    "90ea9300bdd6fdcb1c015fa13913dbdfcaf163087e78bdeb6b17795a97c5e9a3"
)
EBOOT_SHA256 = (
    "2fc13361b19aafc79c70e18efcc79e02933abf8077295d2f4e5449f3e1ddd7ea"
)
LINKED_ELF_SHA256 = (
    "db02d837cb369f433834163d6cb85ac77ebfdf908430553e690c13b22f514568"
)
RAW_OPENMW_SHA256 = (
    "308a9a6d45e8c2cb48f0452fc525f3afbbedf2fcc6339abd0a4423464f2c8c03"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
NAME_SENTINEL = Path("USRDIR/openmw/wp1054-canonical-name-commit.enabled")
TRAVERSAL_SENTINEL = Path(
    "USRDIR/openmw/wp1055-canonical-race-traversal.enabled"
)
TRAVERSAL_SENTINEL_DATA = b"wp1055-canonical-race-traversal-v27\n"
ACCEPTED_NAME_ROOT = ROOT / (
    "reports/runtime/wp1054-owned-goty-canonical-name-commit-rpcs3-0001"
)
ACCEPTED_NAME_RESULT_SHA256 = (
    "0963d473238655b50b7c6f15742008a3a22cc027b661e131b936bfaa59ed31ac"
)
ACCEPTED_NAME_TTY_SHA256 = (
    "8a8ae62eacea65cc703d2db27c6e5f35fd2f21a488cf07e1c96ff7b45db5161f"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def manifest_dict(path: Path) -> dict[str, str]:
    return {
        relative.as_posix(): digest
        for digest, relative in stage_wp770.parse_manifest(path)
    }


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1055-linked.elf").resolve(
        strict=True
    )
    output_root = stage_wp770.validate_output_root(output_root)

    if sha256_file(source_result_path) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1055 source result drifted")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1055 source manifest drifted")
    if sha256_file(source_stage / EBOOT_PATH) != SOURCE_EBOOT_SHA256:
        raise ValueError("WP-1055 source EBOOT drifted")
    if sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-1055 EBOOT drifted")
    if sha256_file(linked_elf) != LINKED_ELF_SHA256:
        raise ValueError("WP-1055 linked ELF drifted")

    accepted_result_path = (ACCEPTED_NAME_ROOT / "result.json").resolve(
        strict=True
    )
    accepted_tty_path = (ACCEPTED_NAME_ROOT / "TTY.log").resolve(strict=True)
    if sha256_file(accepted_result_path) != ACCEPTED_NAME_RESULT_SHA256:
        raise ValueError("WP-1055 accepted name result drifted")
    if sha256_file(accepted_tty_path) != ACCEPTED_NAME_TTY_SHA256:
        raise ValueError("WP-1055 accepted name TTY drifted")
    accepted = json.loads(accepted_result_path.read_text(encoding="utf-8-sig"))
    if not (
        accepted["passed"]
        and accepted["wp1054_gate_passed"]
        and accepted["wp1054_name_commit_count"] == 1
        and accepted["wp1054_name_stage_advance_count"] == 1
        and accepted["wp1054_std_bad_alloc_count"] == 0
    ):
        raise ValueError("WP-1055 inherited canonical-name contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 373:
        raise ValueError("WP-1055 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1055 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1055 source file drifted: {relative}")
    if NAME_SENTINEL.as_posix() not in source_entries:
        raise ValueError("WP-1055 source omitted the canonical-name sentinel")
    if TRAVERSAL_SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1055 source already has the traversal sentinel")

    config = (source_stage / stage_wp1052.CONFIG_PATH).read_text(encoding="utf-8")
    if "skip-menu=true" not in config or "new-game=true" not in config:
        raise ValueError("WP-1055 source is not canonical New Game")
    if "start=" in config:
        raise ValueError("WP-1055 source retained a forced cell")
    if (source_stage / "USRDIR/openmw/session-mode.txt").read_bytes() != b"single-player\n":
        raise ValueError("WP-1055 source is not explicitly single-player")

    owned = stage_wp805.verify_owned_content(
        data_root.resolve(strict=True),
        profile_path.resolve(strict=True),
        reference_audit_path.resolve(strict=True),
    )
    building = output_root.parent / f".{output_root.name}.building"
    for candidate in (building, output_root if force else None):
        if candidate is not None and candidate.exists():
            stage_wp805._remove_output_tree(candidate)
    if output_root.exists():
        raise FileExistsError(f"output already exists: {output_root}")

    stage = building / "stage"
    stage.mkdir(parents=True)
    try:
        for _, relative in entries:
            source = eboot if relative == EBOOT_PATH else source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        (stage / TRAVERSAL_SENTINEL).write_bytes(TRAVERSAL_SENTINEL_DATA)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        if stage_files != 374:
            raise AssertionError("WP-1055 stage file count drifted")
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[TRAVERSAL_SENTINEL.as_posix()] = hashlib.sha256(
            TRAVERSAL_SENTINEL_DATA
        ).hexdigest()
        if output_entries != expected_entries:
            raise AssertionError(
                "WP-1055 differs from WP1054 beyond EBOOT and one sentinel"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1055",
            "purpose": (
                "ordinary controller traversal from the canonical prison-ship "
                "name stage to the vanilla race-selection dialog"
            ),
            "source_checkpoint": "67b4035+WP1055",
            "source_work_package": "WP-1054",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "source_files": 373,
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "raw_openmw_sha256": RAW_OPENMW_SHA256,
            "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
            "eboot_bytes": eboot.stat().st_size,
            "eboot_sha256": EBOOT_SHA256,
            "linked_imports": 640,
            "explicit_session_selector": "single-player",
            "network_layer_expected": False,
            "forced_start_cell_present": False,
            "skip_main_menu": True,
            "normal_new_game_sequence": True,
            "diagnostic_name_commit_enabled": True,
            "diagnostic_race_traversal_enabled": True,
            "diagnostic_route": "SDL controller axes/buttons through OpenMW input",
            "race_trigger_script_goal_x": -8914.0,
            "race_trigger_script_goal_y": -73093.0,
            "race_trigger_script_distance": 108.0,
            "race_trigger_guard_ref": "chargen dock guard",
            "race_trigger_guard_refresh_seconds": 0.5,
            "race_trigger_hold_distance": 80.0,
            "race_trigger_hold_expected": False,
            "race_trigger_controls_disable_precedes_hold": True,
            "race_trigger_slowdown_distance": 160.0,
            "race_trigger_final_raw_magnitude": 8000,
            "race_trigger_timeout_seconds": 15.0,
            "race_trigger_target_basis": "owned Morrowind.esm CharGenRaceNPC",
            "startup_sentinel_paths_cached": 32,
            "startup_sentinel_cached_flags": 28,
            "per_draw_fragment_sentinel_checks_cached": 3,
            "race_progress_sim_fps_instrumented": True,
            "osk_container_early_reserve_bytes": 2 * 1024 * 1024,
            "osk_container_post_use_release_enabled": True,
            "later_osk_container_recreated_on_demand": True,
            "native_sun_disc_enabled": True,
            "legacy_sun_occlusion_queries_enabled": False,
            "legacy_sun_flash_enabled": False,
            "legacy_sun_glare_enabled": False,
            "music_start_minimum_available_bytes": 8 * 1024 * 1024,
            "low_memory_music_retry_seconds": 2.0,
            "repeated_music_request_deduplicated": True,
            "exterior_initial_reference_minimum": 8,
            "exterior_initial_reference_maximum": 20,
            "exterior_activation_memory_floor_bytes": 8 * 1024 * 1024,
            "exterior_nearby_actor_priority": True,
            "exterior_actor_corridor_priority": False,
            "exterior_static_radial_priority": False,
            "exterior_collision_skeleton_priority": True,
            "exterior_collision_skeleton_route_priority": True,
            "exterior_radial_fallback": True,
            "exterior_collision_skeleton_base_ids": [
                "CharGen_ship_trapdoor",
                "CharGenCollision - extra",
                "chargen boat",
                "chargen_plank",
                "ex_de_docks_center",
                "ex_de_docks_end",
            ],
            "exterior_initial_reference_trace_enabled": True,
            "dock_collision_minimum_player_z": 50.0,
            "dock_collision_continuity_expected": True,
            "spatial_sound_load_minimum_available_bytes": 8 * 1024 * 1024,
            "low_memory_spatial_sound_retry_seconds": 2.0,
            "spatial_sound_load_deferral_enabled": True,
            "race_selection_preview_width": 256,
            "race_selection_preview_height": 256,
            "race_selection_preview_baseline_width": 512,
            "race_selection_preview_baseline_height": 512,
            "chargen_world_suspension_enabled": True,
            "chargen_world_suspension_preserves_actors": True,
            "character_preview_memory_stages_instrumented": True,
            "race_selection_preview_low_memory_fallback_enabled": True,
            "race_selection_preview_minimum_available_bytes": 6 * 1024 * 1024,
            "race_selection_preview_model_expected": False,
            "race_selection_controls_expected": True,
            "direct_player_position_write": False,
            "direct_teleport": False,
            "engine_console_used": False,
            "expected_first_cell": "Imperial Prison Ship",
            "expected_hatch_ref_id": "chargen_shipdoor",
            "expected_terminal_gui_mode": "GM_Race",
            "race_selection_only": True,
            "character_creation_completion_expected": False,
            "inherited_name_evidence": (
                "reports/runtime/wp1054-owned-goty-canonical-name-commit-rpcs3-0001"
            ),
            "inherited_name_result_sha256": ACCEPTED_NAME_RESULT_SHA256,
            "inherited_name_tty_sha256": ACCEPTED_NAME_TTY_SHA256,
            "inherited_name_gate_passed": True,
            "only_payload_changes_from_wp1054": [
                EBOOT_PATH.as_posix(),
                TRAVERSAL_SENTINEL.as_posix(),
            ],
            "owner_content_linked_not_copied": True,
            "owned_content": owned,
            "payload_manifest_excludes_game_content": True,
            "rpcs3_only": True,
            "physical_hardware_target": False,
            "physical_ps3_evidence": False,
            "tes3mp_specific_work_parked": True,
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
            stage_wp805._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit",
        type=Path,
        default=stage_wp1052.DEFAULT_REFERENCE_AUDIT,
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
