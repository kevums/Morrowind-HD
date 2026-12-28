#!/usr/bin/env python3
"""Stage the WP1059 ordinary-controller canonical race-selection diagnostic."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052
import stage_owned_goty_canonical_race_traversal_wp1055 as stage_wp1055
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1055-owned-goty-canonical-race-traversal-rpcs3-v27"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1059-owned-goty-canonical-race-selection-rpcs3-v3"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1059-canonical-race-selection-nativepack-v4"
)
SOURCE_RESULT_SHA256 = (
    "2155fc550c71dcb8efb68917a1d788da5a0e94a4cd0bba5b06269830c6968fa7"
)
SOURCE_MANIFEST_SHA256 = (
    "fff5954f4e7aedcb4df58207d47d927eabee860085594c1b7e7d3bb9ae7fe8c5"
)
SOURCE_EBOOT_SHA256 = (
    "2fc13361b19aafc79c70e18efcc79e02933abf8077295d2f4e5449f3e1ddd7ea"
)
RAW_OPENMW_SHA256 = (
    "38b0b7a1c8f3a78aeb651fba4d3f2651dc5de0b496283fae296962aae4cb6f52"
)
LINKED_ELF_SHA256 = (
    "3e51ed3d3a9b13a1d0fdaac85682c4b4f2bd6686a00aa946cec278026d0ed153"
)
EBOOT_SHA256 = (
    "1c499adc41195efbdbb32ff62f8677a587191e01c963cb9e96855cd081b16260"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SELECTION_SENTINEL = Path(
    "USRDIR/openmw/wp1059-canonical-race-selection.enabled"
)
SELECTION_SENTINEL_DATA = b"wp1059-canonical-race-selection-v3\n"
ACCEPTED_COLLISION_ROOT = ROOT / (
    "reports/runtime/wp1055-owned-goty-canonical-race-traversal-rpcs3-0032"
)
ACCEPTED_COLLISION_RESULT_SHA256 = (
    "2dcc1c196195d9ed350702418c75f8a5915f0dffcdec40d8098de7ed1dc63ca7"
)
ACCEPTED_COLLISION_TTY_SHA256 = (
    "10cb454a4198381fcf36e28213474b724e8f38107a8e4592edd8f435130b20b6"
)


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
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1059-linked.elf").resolve(
        strict=True
    )
    output_root = stage_wp1055.stage_wp770.validate_output_root(output_root)

    if stage_wp1055.sha256_file(source_result_path) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1059 source result drifted")
    if stage_wp1055.sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1059 source manifest drifted")
    if stage_wp1055.sha256_file(source_stage / EBOOT_PATH) != SOURCE_EBOOT_SHA256:
        raise ValueError("WP-1059 source EBOOT drifted")
    if stage_wp1055.sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-1059 EBOOT drifted")
    if stage_wp1055.sha256_file(linked_elf) != LINKED_ELF_SHA256:
        raise ValueError("WP-1059 linked ELF drifted")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1055"
        and source_result["explicit_session_selector"] == "single-player"
        and not source_result["network_layer_expected"]
        and source_result["diagnostic_race_traversal_enabled"]
        and source_result["dock_collision_continuity_expected"]
        and source_result["exterior_initial_reference_maximum"] == 20
        and source_result["exterior_collision_skeleton_priority"]
        and source_result["race_selection_only"]
        and not source_result["character_creation_completion_expected"]
    ):
        raise ValueError("WP-1059 source stage contract did not pass")

    accepted_result_path = (
        ACCEPTED_COLLISION_ROOT / "result.json"
    ).resolve(strict=True)
    accepted_tty_path = (ACCEPTED_COLLISION_ROOT / "TTY.log").resolve(
        strict=True
    )
    if (
        stage_wp1055.sha256_file(accepted_result_path)
        != ACCEPTED_COLLISION_RESULT_SHA256
    ):
        raise ValueError("WP-1059 accepted collision result drifted")
    if (
        stage_wp1055.sha256_file(accepted_tty_path)
        != ACCEPTED_COLLISION_TTY_SHA256
    ):
        raise ValueError("WP-1059 accepted collision TTY drifted")
    accepted = json.loads(accepted_result_path.read_text(encoding="utf-8-sig"))
    if not (
        accepted["passed"]
        and accepted["wp1055_gate_passed"]
        and accepted["wp1055_race_selection_reached"]
        and accepted["wp1057_dock_collision_continuity"]
        and accepted["wp1057_terminal_player_z"] >= 50.0
        and accepted["wp1055_std_bad_alloc_count"] == 0
        and accepted["fatal_lines"] == 0
        and not accepted["physical_ps3_evidence"]
    ):
        raise ValueError("WP-1059 inherited collision-safe race gate did not pass")

    entries = stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 374:
        raise ValueError("WP-1059 source file count drifted")
    source_entries = stage_wp1055.manifest_dict(source_manifest)
    if SELECTION_SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1059 source already has the selection sentinel")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1059 source file is missing or unsafe: {relative}")
        if stage_wp1055.sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1059 source file drifted: {relative}")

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
        (stage / SELECTION_SENTINEL).write_bytes(SELECTION_SENTINEL_DATA)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        if stage_files != 375:
            raise AssertionError("WP-1059 stage file count drifted")
        output_entries = stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[SELECTION_SENTINEL.as_posix()] = hashlib.sha256(
            SELECTION_SENTINEL_DATA
        ).hexdigest()
        if output_entries != expected_entries:
            raise AssertionError(
                "WP-1059 differs from WP1055 beyond EBOOT and one sentinel"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1059",
                "purpose": (
                    "ordinary controller acceptance of the canonical race "
                    "dialog, first-time return to the world, and collision "
                    "continuity across the chargen preview"
                ),
                "source_checkpoint": "5e49a45+WP1059",
                "source_work_package": "WP-1055/WP-1058",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "source_files": 374,
                "stage_files": stage_files,
                "payload_manifest_sha256": stage_wp1055.sha256_file(
                    output_manifest
                ),
                "raw_openmw_sha256": RAW_OPENMW_SHA256,
                "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
                "eboot_bytes": eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "linked_imports": 640,
                "diagnostic_race_selection_enabled": True,
                "race_selection_controller_button": "SDL_CONTROLLER_BUTTON_X",
                "race_selection_button_press_delay_seconds": 0.5,
                "race_selection_transition_timeout_seconds": 5.0,
                "race_selection_direct_race_setter": False,
                "race_selection_direct_gui_callback": False,
                "race_selection_console_used": False,
                "race_selection_expected": True,
                "race_selection_only": False,
                "expected_terminal_gui_mode": "GM_Game",
                "expected_character_creation_stage": 2,
                "canonical_first_time_race_returns_to_world": True,
                "chargen_collision_skeleton_preserved": True,
                "chargen_scene_preloader_skipped": True,
                "low_memory_cloud_suppression_enabled": True,
                "low_memory_cloud_floor_bytes": 2 * 1024 * 1024,
                "cloud_texture_allocation_bytes": 1024 * 1024,
                "repeated_cloud_allocation_attempt_prevented": True,
                "character_creation_completion_expected": False,
                "inherited_collision_evidence": (
                    "reports/runtime/"
                    "wp1055-owned-goty-canonical-race-traversal-rpcs3-0032"
                ),
                "inherited_collision_result_sha256": (
                    ACCEPTED_COLLISION_RESULT_SHA256
                ),
                "inherited_collision_tty_sha256": ACCEPTED_COLLISION_TTY_SHA256,
                "inherited_collision_gate_passed": True,
                "only_payload_changes_from_wp1055": [
                    EBOOT_PATH.as_posix(),
                    SELECTION_SENTINEL.as_posix(),
                ],
                "owned_content": owned,
                "rpcs3_only": True,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "tes3mp_specific_work_parked": True,
            }
        )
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
