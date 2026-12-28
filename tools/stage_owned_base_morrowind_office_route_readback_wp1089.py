#!/usr/bin/env python3
"""Stage the base-Morrowind office route and settled-frame readback diagnostic."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_base_morrowind_office_headroom_wp1088 as stage_wp1088
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052
import stage_owned_goty_canonical_race_traversal_wp1055 as stage_wp1055
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1088-owned-base-morrowind-office-headroom-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1089-office-route-readback-nativepack-v1"
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1089-owned-base-morrowind-office-route-readback-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "facfb0d0c3a497df6e3791de5c5c09aabe2db41a997865eef9b742c03398eb6f"
SOURCE_MANIFEST_SHA256 = "fa9aefa1f0bd6ff94e588a2439470372011c9abebeb9aa251466cf6b581c9b84"
SOURCE_EBOOT_SHA256 = stage_wp1088.EBOOT_SHA256
RAW_OPENMW_SHA256 = "05c3bd01013aff5789667ba53a39e58b6ea5a669489ccc48f13694fdd183d678"
LINKED_ELF_SHA256 = "12501f99776735406c24fb35b3d7915707bb3c20fc4f9cd300ac803cd8a1bdf9"
EBOOT_SHA256 = "b61b619f7c15a2e90b05dd64c3552c070966af1720fe187e79cf8fdc2094a389"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
OFFICE_READBACK_SENTINEL = Path("USRDIR/openmw/wp961-door-activation.enabled")
OFFICE_READBACK_SENTINEL_DATA = b"WP-1089 settled Census office readback diagnostic.\n"


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    sha256_file = stage_wp1055.sha256_file
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1089-linked.elf").resolve(strict=True)
    output_root = stage_wp1055.stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (eboot, EBOOT_SHA256),
        (linked_elf, LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1089 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1088"
        and source_result["base_morrowind_only"]
        and source_result["same_eboot_as_wp1086"]
        and source_result["registered_content"] == ["Morrowind.esm"]
        and source_result["registered_archives"] == ["Morrowind.bsa"]
        and not source_result["final_expansion_support_claimed"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1089 source-stage contract did not pass")

    entries = stage_wp1055.stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 377:
        raise ValueError("WP-1089 source file count drifted")
    source_entries = stage_wp1055.manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1089 source file drifted: {relative}")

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
        sentinel = stage / OFFICE_READBACK_SENTINEL
        if sentinel.exists():
            raise AssertionError("WP-1089 office readback sentinel already exists")
        sentinel.write_bytes(OFFICE_READBACK_SENTINEL_DATA)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp1055.stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = stage_wp1055.manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[OFFICE_READBACK_SENTINEL.as_posix()] = sha256_file(sentinel)
        if output_entries != expected_entries:
            raise AssertionError("WP-1089 changed unexpected payloads")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1089",
                "purpose": (
                    "route around the Census office obstruction using SDL controller "
                    "axes and capture a settled office framebuffer"
                ),
                "source_work_package": "WP-1068",
                "source_stage_work_package": "WP-1088",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 378,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "raw_openmw_sha256": RAW_OPENMW_SHA256,
                "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
                "eboot_bytes": eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "same_eboot_as_wp1086": False,
                "optimized_loaded_image_bytes": 57_411_176,
                "loaded_image_growth_vs_wp1068_bytes": 6_384,
                "keyframe_cache_miss_trace_enabled": False,
                "office_route_source": "owned Morrowind.esm cell reference placements",
                "office_route_waypoints": [[-16.0, 32.0], [160.0, 32.0]],
                "office_route_input": "SDL controller axes through OpenMW movement",
                "direct_player_position_write": False,
                "direct_teleport": False,
                "engine_console_used": False,
                "office_readback_enabled": True,
                "office_readback_settle_seconds": 2.0,
                "office_readback_ready_marker": (
                    "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_ready.txt"
                ),
                "office_readback_image": (
                    "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_frame.ppm"
                ),
                "door_activation_input_automation_suppressed_during_class_route": True,
                "visible_office_claimed": False,
                "final_expansion_support_claimed": False,
                "diagnostic_profile_only": True,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "rpcs3_only": True,
                "only_payload_changes_from_wp1088": [
                    EBOOT_PATH.as_posix(), OFFICE_READBACK_SENTINEL.as_posix()
                ],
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
        "--reference-audit",
        type=Path,
        default=stage_wp1052.DEFAULT_REFERENCE_AUDIT,
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.output_root, args.data_root, args.profile, args.reference_audit, args.force
    )
    print(
        "WP1089_STAGE_COMPLETE "
        f"output={args.output_root.resolve()} files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
