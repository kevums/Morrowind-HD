#!/usr/bin/env python3
"""Stage the WP1130 4096-unit view candidate on the WP1129 compressed renderer."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = (
    ROOT
    / "artifacts/diagnostics/"
    "wp1128-owned-base-morrowind-tree-native-submission-rpcs3-v5"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1129-compressed-mip-nativepack-v3"
DEFAULT_OUTPUT_ROOT = (
    ROOT
    / "artifacts/diagnostics/"
    "wp1130-owned-base-morrowind-compressed-view-distance-4096-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = "26ad8ec774df69940a44ad8ee4c6bf94c43d9828f8ba35061ae6e1268c55ccf0"
SOURCE_MANIFEST_SHA256 = "badb30567c4aa85f0afb425744cfc34620fb96fb6bad35ee7cea262c581cf534"
CONTROL_EBOOT_SHA256 = "a8572b84a57912f174525cc7464d67feada19621292234426912efffb9d98f52"
EBOOT_SHA256 = "33136ca11910218cd2cb42fc489d882c6361cdaca7635356452c1054cdedde0d"
RAW_SHA256 = "8dd6fad9e2a581a30dd1c7d6af0cfdffee713378ecf1795ba6425e670a6ee2e2"
LINKED_SHA256 = "72478e36da89973bf07fbaedadbe403e968dbac4015d7d8509a9de2a12537f82"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SETTINGS_PATH = Path("USRDIR/config/openmw/settings.cfg")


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
            raise ValueError(f"WP-1130 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1128"
        and source_result.get("candidate_viewing_distance") == 3072
        and source_result.get("viewing_distance_only_settings_change") is True
        and source_result.get("wp1128_eboot_sha256") == CONTROL_EBOOT_SHA256
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1130 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 391:
        raise ValueError("WP-1130 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if (
            not source.is_file()
            or source.is_symlink()
            or stage_wp770.sha256_file(source) != expected_hash
        ):
            raise ValueError(f"WP-1130 source file drifted: {relative}")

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
        settings = stage / SETTINGS_PATH
        settings_text = settings.read_text(encoding="utf-8")
        control_view_distance = "viewing distance = 3072"
        candidate_view_distance = "viewing distance = 4096"
        if settings_text.count(control_view_distance) != 1:
            raise ValueError("WP-1130 control viewing distance drifted")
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
        if output_entries != expected_entries:
            raise AssertionError("WP-1130 changed payloads beyond EBOOT and settings")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        for key in (
            "wp1128_raw_openmw_sha256",
            "wp1128_linked_elf_sha256",
            "wp1128_eboot_sha256",
            "only_payload_changes_from_wp1127",
        ):
            result.pop(key, None)
        result.update(
            {
                "work_package": "WP-1130",
                "purpose": "Re-evaluate the 4096-unit single-player view after native compressed mip residency recovers RSX memory",
                "source_stage_work_package": "WP-1128",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 391,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "control_viewing_distance": 3072,
                "candidate_viewing_distance": 4096,
                "viewing_distance_only_settings_change": True,
                "compressed_texture_residency_enabled": True,
                "compressed_texture_encodings": ["Dxt1", "Dxt23", "Dxt45"],
                "compressed_texture_mip_chains_enabled": True,
                "mygui_compressed_source_argb_fallback": True,
                "compressed_upload_argb_retry_enabled": True,
                "diagnostic_only": True,
                "release_behavior_promoted": False,
                "production_behavior_changed": True,
                "control_wp1128_eboot_sha256": CONTROL_EBOOT_SHA256,
                "wp1129_raw_openmw_sha256": RAW_SHA256,
                "wp1129_linked_elf_sha256": LINKED_SHA256,
                "wp1129_eboot_sha256": EBOOT_SHA256,
                "raw_openmw_sha256": RAW_SHA256,
                "eboot_sha256": EBOOT_SHA256,
                "ps3_opd_size_hex": "0x2805c0",
                "unsafe_extra_function_descriptors": 0,
                "only_payload_changes_from_wp1128": [
                    EBOOT_PATH.as_posix(),
                    SETTINGS_PATH.as_posix(),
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
        f"WP1130_STAGE_COMPLETE output={args.output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
