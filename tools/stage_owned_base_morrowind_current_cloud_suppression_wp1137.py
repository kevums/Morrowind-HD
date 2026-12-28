#!/usr/bin/env python3
"""Stage the current marsh-facing image with only cloud pass 2 suppressed."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "artifacts/diagnostics/wp1135-owned-base-morrowind-third-write-normals-rpcs3-v1"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1137-owned-base-morrowind-cloud-suppressed-rpcs3-v1"
SOURCE_RESULT_SHA256 = "7de968fe19fdabd5a1d3b1d6e8ee7ba6e8d037c45f2499a26a9c78485e024def"
SOURCE_MANIFEST_SHA256 = "6af547fa67fc3210a9c7184984411a73c51d6ee78adaed0b0a7eff6566c9a316"
EBOOT_SHA256 = "2d9906a981507ff867e7de83aa6d6ad02181286cf75f25aa49223cea941bfa6d"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
CLOUD_SUPPRESSION_SENTINEL = Path("USRDIR/openmw/wp1002-suppress-clouds.enabled")
CLOUD_SUPPRESSION_CONTENTS = (
    b"WP-1137 suppresses only native sky cloud pass 2 for a same-EBOOT framebuffer comparison.\n"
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
    output_root = stage_wp770.validate_output_root(output_root)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != expected:
            raise ValueError(f"WP-1137 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1135"
        and source_result.get("wp1134_third_layer_program_class") == "write-normals"
        and source_result.get("wide_exterior_view_mode") == "marsh-view"
        and source_result.get("wide_exterior_marsh_view_enabled") is True
        and source_result.get("candidate_viewing_distance") == 4096
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1137 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    source_entries = manifest_dict(source_manifest)
    if len(entries) != 395 or CLOUD_SUPPRESSION_SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1137 source manifest shape drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or stage_wp770.sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1137 source file drifted: {relative}")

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
        sentinel = stage / CLOUD_SUPPRESSION_SENTINEL
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(CLOUD_SUPPRESSION_CONTENTS)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[CLOUD_SUPPRESSION_SENTINEL.as_posix()] = stage_wp770.sha256_file(sentinel)
        if manifest_dict(output_manifest) != expected_entries:
            raise AssertionError("WP-1137 changed payloads beyond the cloud-suppression sentinel")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1137",
                "purpose": "Measure current cloud pass 2 framebuffer contribution against the unchanged WP1135 marsh control",
                "source_stage_work_package": "WP-1135",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 396,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "eboot_sha256": EBOOT_SHA256,
                "same_eboot_as_wp1135": True,
                "wp1137_cloud_pass_variant": "suppressed",
                "wp1137_cloud_pass": 2,
                "wp1137_atmosphere_pass_unchanged": True,
                "only_payload_changes_from_wp1135": [
                    {"path": CLOUD_SUPPRESSION_SENTINEL.as_posix(), "change": "added"}
                ],
                "diagnostic_only": True,
                "release_behavior_promoted": False,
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
    parser.add_argument("--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.output_root, args.data_root, args.profile, args.reference_audit, args.force
    )
    print(
        f"WP1137_STAGE_COMPLETE output={args.output_root.resolve()} "
        f"files={result['stage_files']} manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
