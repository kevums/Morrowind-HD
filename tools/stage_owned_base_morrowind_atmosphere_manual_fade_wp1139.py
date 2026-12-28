#!/usr/bin/env python3
"""Stage same-EBOOT current atmosphere-fade control/candidate images."""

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
EBOOT_SOURCE = ROOT / "artifacts/diagnostics/wp1139-atmosphere-manual-fade-nativepack-v1/EBOOT.BIN"
SOURCE_RESULT_SHA256 = "7de968fe19fdabd5a1d3b1d6e8ee7ba6e8d037c45f2499a26a9c78485e024def"
SOURCE_MANIFEST_SHA256 = "6af547fa67fc3210a9c7184984411a73c51d6ee78adaed0b0a7eff6566c9a316"
SOURCE_EBOOT_SHA256 = "2d9906a981507ff867e7de83aa6d6ad02181286cf75f25aa49223cea941bfa6d"
EBOOT_SHA256 = "f5004ed665738cc866c895fdc4f61c1c3cc0fcc015374046b1f91b67c421b6e1"
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL = Path("USRDIR/openmw/wp1139-atmosphere-manual-fade.enabled")
SENTINEL_CONTENTS = (
    "WP-1139 enables the release-disabled manual pass-0 atmosphere fade.\n"
)
VARIANTS = {
    "control": {
        "output": "wp1139-owned-base-morrowind-atmosphere-control-rpcs3-v1",
        "manual_fade": False,
    },
    "manual-fade": {
        "output": "wp1139-owned-base-morrowind-atmosphere-manual-fade-rpcs3-v1",
        "manual_fade": True,
    },
}


def manifest_dict(path: Path) -> dict[str, str]:
    return {relative.as_posix(): digest for digest, relative in stage_wp770.parse_manifest(path)}


def build_stage(
    variant: str,
    output_root: Path | None,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    config = VARIANTS[variant]
    output_root = output_root or ROOT / "artifacts/diagnostics" / str(config["output"])
    output_root = stage_wp770.validate_output_root(output_root)
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (EBOOT_SOURCE, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != expected:
            raise ValueError(f"WP-1139 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1135"
        and source_result.get("wp1134_third_layer_program_class") == "write-normals"
        and source_result.get("wide_exterior_view_mode") == "marsh-view"
        and source_result.get("wide_exterior_marsh_view_enabled") is True
        and source_result.get("candidate_viewing_distance") == 4096
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1139 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    source_entries = manifest_dict(source_manifest)
    if len(entries) != 395 or SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1139 source manifest shape drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink() or stage_wp770.sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1139 source file drifted: {relative}")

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
            source = EBOOT_SOURCE if relative == EBOOT_PATH else source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        if config["manual_fade"]:
            sentinel = stage / SENTINEL
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_text(SENTINEL_CONTENTS, encoding="utf-8")

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        changes: list[dict[str, str]] = [
            {"path": EBOOT_PATH.as_posix(), "change": "replaced"}
        ]
        if config["manual_fade"]:
            expected_entries[SENTINEL.as_posix()] = stage_wp770.sha256_file(stage / SENTINEL)
            changes.append({"path": SENTINEL.as_posix(), "change": "added"})
        if manifest_dict(output_manifest) != expected_entries:
            raise AssertionError("WP-1139 payload differs beyond EBOOT and selected sentinel")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1139",
                "purpose": f"Evaluate current pass-0 atmosphere fade variant {variant}",
                "source_stage_work_package": "WP-1135",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_files": 396 if config["manual_fade"] else 395,
                "payload_manifest_sha256": stage_wp770.sha256_file(output_manifest),
                "eboot_sha256": EBOOT_SHA256,
                "same_eboot_as_wp1139_pair": True,
                "wp1139_atmosphere_fade_variant": variant,
                "wp1139_manual_atmosphere_fade_enabled": bool(config["manual_fade"]),
                "wp1139_hardware_atmosphere_blend_disabled": bool(config["manual_fade"]),
                "wp1139_fog_clear_background_preserved": True,
                "wp1139_world_depth_occlusion_preserved": True,
                "only_payload_changes_from_wp1135": changes,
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
    parser.add_argument("--variant", choices=sorted(VARIANTS), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp1052.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.variant, args.output_root, args.data_root,
        args.profile, args.reference_audit, args.force,
    )
    print(
        f"WP1139_STAGE_COMPLETE variant={args.variant} "
        f"output={args.output_root or VARIANTS[args.variant]['output']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
