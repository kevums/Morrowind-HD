#!/usr/bin/env python3
"""Stage the WP1128 single-reference scene-to-native-RSX trace from WP1127."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1127-owned-base-morrowind-camera-visible-far-rebalance-rpcs3-v1"
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1128-tree-native-submission-nativepack-v2"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1128-owned-base-morrowind-tree-native-submission-rpcs3-v5"
SOURCE_RESULT_SHA256 = "771a69b6f2f6ed59eef519781fa7d5d2b99149dfd7c535026633a1b800829720"
SOURCE_MANIFEST_SHA256 = "1e45e9c758426053877ac0c7f945159cc0eca428099fc306c9f17916c495bfe2"
CONTROL_EBOOT_SHA256 = "8e114a6e3f22a663fcc6b4d69fdfdd8abfdf8267ed077689f6fdb278c3d185ef"
RAW_SHA256 = "82e2b2229eab323f83d001bb8c72e633d20a3bf1286a9efbc28dab10a0d8f20f"
LINKED_SHA256 = "fceabe66d9a74f08d29fd7ac7bdc4150ceeb2e32761492785f1cae2626083148"
EBOOT_SHA256 = "a8572b84a57912f174525cc7464d67feada19621292234426912efffb9d98f52"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SETTINGS_PATH = Path("USRDIR/config/openmw/settings.cfg")
TRACE_SENTINEL = Path("USRDIR/openmw/wp1128-tree-native-submission.enabled")
TRACE_SENTINEL_DATA = (
    b"WP-1128 traces flora_bc_tree_02 refnum 266883 from insertion through native RSX submission.\n"
)
CENSUS_SENTINEL = Path("USRDIR/openmw/wp981-perspective-worldlit-census.enabled")
CENSUS_SENTINEL_DATA = (
    b"WP-1128 v3 correlates the exact target tree with the existing native clip-space census.\n"
)


def manifest_dict(path: Path) -> dict[str, str]:
    return {relative.as_posix(): digest for digest, relative in stage_wp770.parse_manifest(path)}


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
    native_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, CONTROL_EBOOT_SHA256),
        (native_eboot, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != expected:
            raise ValueError(f"WP-1128 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1127"
        and source_result.get("camera_visible_far_priority_release_default") is True
        and source_result.get("activation_memory_floor_bytes") == 8 * 1024 * 1024
        and source_result.get("wp1127_eboot_sha256") == CONTROL_EBOOT_SHA256
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1128 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 389:
        raise ValueError("WP-1128 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    if TRACE_SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1128 trace sentinel unexpectedly exists in source")
    if CENSUS_SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-981 census sentinel unexpectedly exists in source")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if (
            not source.is_file()
            or source.is_symlink()
            or stage_wp770.sha256_file(source) != expected_hash
        ):
            raise ValueError(f"WP-1128 source file drifted: {relative}")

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
            source = source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        shutil.copy2(native_eboot, stage / EBOOT_PATH)
        sentinel = stage / TRACE_SENTINEL
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(TRACE_SENTINEL_DATA)
        census_sentinel = stage / CENSUS_SENTINEL
        census_sentinel.write_bytes(CENSUS_SENTINEL_DATA)
        settings = stage / SETTINGS_PATH
        settings_text = settings.read_text(encoding="utf-8")
        control_view_distance = "viewing distance = 2048"
        candidate_view_distance = "viewing distance = 3072"
        if settings_text.count(control_view_distance) != 1:
            raise ValueError("WP-1128 control viewing distance drifted")
        settings.write_text(
            settings_text.replace(control_view_distance, candidate_view_distance),
            encoding="utf-8",
        )

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[SETTINGS_PATH.as_posix()] = stage_wp770.sha256_file(settings)
        expected_entries[TRACE_SENTINEL.as_posix()] = stage_wp770.sha256_file(sentinel)
        expected_entries[CENSUS_SENTINEL.as_posix()] = stage_wp770.sha256_file(census_sentinel)
        if output_entries != expected_entries:
            raise AssertionError(
                "WP-1128 changed payloads beyond EBOOT, settings, and diagnostic sentinels"
            )
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        for key in (
            "wp1127_raw_openmw_sha256",
            "wp1127_linked_elf_sha256",
            "wp1127_eboot_sha256",
            "only_payload_changes_from_wp1125",
        ):
            result.pop(key, None)
        result.update(
            {
                "work_package": "WP-1128",
                "purpose": "A/B the confirmed 2048-unit fog/far-plane cutoff at a bounded 3072 while tracing one resident Bitter Coast tree",
                "source_stage_work_package": "WP-1127",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 391,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "target_reference_id": "flora_bc_tree_02",
                "target_refnum": 266883,
                "target_model": "f\\Flora_BC_Tree_02.NIF",
                "target_position": [-10148.548828125, -75955.78125, 971.9085083007812],
                "target_scale": 2.0,
                "target_runtime_content_file": 1,
                "target_runtime_content_predecessor": "builtin.omwscripts",
                "trace_sentinel": TRACE_SENTINEL.as_posix(),
                "trace_sentinel_sha256": stage_wp770.sha256_file(sentinel),
                "clip_census_sentinel": CENSUS_SENTINEL.as_posix(),
                "clip_census_sentinel_sha256": stage_wp770.sha256_file(census_sentinel),
                "control_viewing_distance": 2048,
                "candidate_viewing_distance": 3072,
                "viewing_distance_only_settings_change": True,
                "trace_event_limit": 512,
                "trace_boundaries": [
                    "scene_insertion",
                    "render_leaf_rejection_or_emission",
                    "finite_shader_mapping",
                    "shadow_handoff_preparation",
                    "native_resource_emission",
                    "native_draw_submission",
                ],
                "diagnostic_only": True,
                "release_behavior_promoted": False,
                "production_behavior_changed": False,
                "control_wp1127_eboot_sha256": CONTROL_EBOOT_SHA256,
                "wp1128_raw_openmw_sha256": RAW_SHA256,
                "wp1128_linked_elf_sha256": LINKED_SHA256,
                "wp1128_eboot_sha256": EBOOT_SHA256,
                "raw_openmw_sha256": RAW_SHA256,
                "eboot_sha256": EBOOT_SHA256,
                "ps3_opd_size_hex": "0x280578",
                "unsafe_extra_function_descriptors": 0,
                "only_payload_changes_from_wp1127": [
                    EBOOT_PATH.as_posix(),
                    SETTINGS_PATH.as_posix(),
                    TRACE_SENTINEL.as_posix(),
                    CENSUS_SENTINEL.as_posix(),
                ],
                "broad_world_complete": False,
                "single_player_start_to_visible_world_gate_complete": False,
                "tes3mp_start_to_visible_world_gate_complete": False,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "rpcs3_only": True,
                "owned_content": owned,
            }
        )
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        building.rename(output_root)
        return result
    except Exception:
        if building.exists():
            stage_wp805._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT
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
    print(
        f"WP1128_STAGE_COMPLETE output={args.output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
