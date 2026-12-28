#!/usr/bin/env python3
"""Stage the WP1064 MinSizeRel single-player memory diagnostic."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052
import stage_owned_goty_canonical_race_traversal_wp1055 as stage_wp1055
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1063-owned-goty-single-player-footprint-rpcs3-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1064-owned-goty-minsizerel-single-player-rpcs3-v12"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1064-minsizerel-single-player-nativepack-v12"
)
SOURCE_RESULT_SHA256 = (
    "ae0aa1a88fd9993804145d453cff56b706c54f67e851515221cb881fda367ea8"
)
SOURCE_MANIFEST_SHA256 = (
    "3425c28b97a64ba0e3e47014259ff4426359c107d3ad2601362f918da6faf74c"
)
SOURCE_EBOOT_SHA256 = (
    "f258491ec95664e05af4cbc2e75dc3d5f21cc336fe185401d1cfa1e2f7cefd98"
)
RAW_OPENMW_SHA256 = (
    "ac567f394e1b3dc02583b6a5cb9e88ddb96b6203012ec8ad31464a451f3d42f9"
)
LINKED_ELF_SHA256 = (
    "c2dcdd2866e3dc8197e554b8c246af63a23f6fd97fa5eadec4cbf3956b6baa42"
)
EBOOT_SHA256 = (
    "fa790e734c7e37ffab76edc032d1c722342e3464a9cc1c9f64188e9a088d6b5f"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    sha256_file = stage_wp1055.sha256_file
    manifest_dict = stage_wp1055.manifest_dict
    stage_wp770 = stage_wp1055.stage_wp770
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (
        NATIVEPACK_ROOT / "openmw-wp1064-linked.elf"
    ).resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (eboot, EBOOT_SHA256),
        (linked_elf, LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1064 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1063"
        and source_result["explicit_session_selector"] == "single-player"
        and not source_result["network_layer_expected"]
        and source_result["single_player_first_image"]
        and not source_result["tes3mp_session_layer_compiled"]
        and source_result["known_exterior_world_blank_beyond_retained_corridor"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1064 source stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 377:
        raise ValueError("WP-1064 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1064 source is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1064 source file drifted: {relative}")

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

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        if output_entries != expected_entries:
            raise AssertionError("WP-1064 differs from WP1063 beyond the EBOOT")
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1064",
                "purpose": (
                    "measure whether a whole-engine MinSizeRel image recovers "
                    "enough memory to activate the exterior world or enter "
                    "the Census Office without suppressing content"
                ),
                "source_work_package": "WP-1063",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "source_files": 377,
                "stage_files": 377,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "raw_openmw_sha256": RAW_OPENMW_SHA256,
                "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
                "eboot_bytes": eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "linked_imports": 585,
                "minsizerel_engine_image": True,
                "patched_gcc_13_2_os_inline_savres": True,
                "inline_savres_branch_count": 0,
                "gcc_inline_savres_overlay_sha256": (
                    "122a983b1094121d1e48a05cb7c85890ec04309bb1b20fc3c7474229f9761546"
                ),
                "gcc_cc1plus_sha256": (
                    "f1850efffbe88e9ce9da2d142ac9f4cff7b7e47603c57af41807b8af852f958e"
                ),
                "abi_return_address_corruption_repaired": True,
                "filesystem_translation_units_o2": 6,
                "static_values_translation_unit_o2": True,
                "enum_sanitizer_translation_unit_o2": True,
                "main_stack_bias_enabled": False,
                "main_stack_bias_bytes": 0,
                "baseline_main_frame_bytes": 160,
                "optimized_main_frame_bytes": 160,
                "main_stack_allocation_bytes_added": 0,
                "default_values_trace_enabled": True,
                "default_values_category_trace_enabled": True,
                "baseline_loaded_image_bytes": 57762944,
                "optimized_loaded_image_bytes": 53539032,
                "loaded_image_bytes_recovered": 4223912,
                "loaded_image_reduction_percent": 7.312,
                "world_content_suppressed_for_optimization": False,
                "known_exterior_world_streaming_complete": False,
                "known_exterior_world_blank_beyond_retained_corridor": True,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "owner_content_linked_not_copied": True,
                "payload_manifest_excludes_game_content": True,
                "only_payload_changes_from_wp1063": [EBOOT_PATH.as_posix()],
                "owned_content": owned,
            }
        )
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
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
