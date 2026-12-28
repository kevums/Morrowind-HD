#!/usr/bin/env python3
"""Stage the clean WP1049 image for an ordinary exterior-actor A/B in RPCS3."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_clean_compact_keys_wp1049 as stage_wp1049


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1049-owned-goty-tes3mp-clean-compact-keys-rpcs3-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1050-owned-goty-tes3mp-clean-exterior-actor-ab-rpcs3-v1"
)
DEFAULT_PROFILE = stage_wp1049.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp1049.DEFAULT_REFERENCE_AUDIT
SOURCE_RESULT_SHA256 = (
    "76b9da6d92f148108360983bda4ff436c7c1c782b7df1396d55e7b9b94334acc"
)
SOURCE_MANIFEST_SHA256 = (
    "d3195703d30d956c49e32480388554b90acf2f7b5db7d7f0dac30b7d0350df01"
)
EBOOT_SHA256 = stage_wp1049.EBOOT_SHA256
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SESSION_SELECTOR = Path("USRDIR/openmw/session-mode.txt")
SINGLE_PLAYER_SENTINEL = Path("USRDIR/openmw/wp894-single-player.enabled")
DIAGNOSTIC_SENTINELS = {
    Path("USRDIR/openmw/wp898-remote-actor-ab.enabled"):
        b"schema=1\n",
    Path("USRDIR/openmw/wp900-remote-actor-preserve-raster.enabled"):
        b"schema=1 preserve=depth,cull,alpha\n",
    Path("USRDIR/openmw/wp901-remote-actor-preserve-source-texture.enabled"):
        b"schema=1 preserve=source-texture\n",
    Path("USRDIR/openmw/wp902-remote-actor-preserve-material.enabled"):
        b"schema=1 preserve=material lighting=ordinary\n",
}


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
    output_root = stage_wp770.validate_output_root(output_root)

    if sha256_file(source_result_path) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1050 clean WP1049 source result drifted")
    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if source_result.get("work_package") != "WP-1049":
        raise ValueError("WP-1050 source is not the clean WP1049 checkpoint")
    if source_result.get("session") != "tes3mp":
        raise ValueError("WP-1050 source is not the TES3MP session stage")
    if source_result.get("deep_trace_sentinels_present") is not False:
        raise ValueError("WP-1050 source retained a deep trace sentinel")
    if source_result.get("compact_quaternion_keys_retained") is not True:
        raise ValueError("WP-1050 source omitted compact quaternion keys")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1050 clean WP1049 source manifest drifted")
    if sha256_file(source_stage / EBOOT_PATH) != EBOOT_SHA256:
        raise ValueError("WP-1050 clean WP1049 EBOOT drifted")
    if (source_stage / SESSION_SELECTOR).read_bytes() != b"tes3mp\n":
        raise ValueError("WP-1050 TES3MP selector drifted")
    if (source_stage / SINGLE_PLAYER_SENTINEL).exists():
        raise ValueError("WP-1050 source unexpectedly selects single-player")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != source_result["stage_files"]:
        raise ValueError("WP-1050 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1050 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1050 source file drifted: {relative}")
    if any(path.as_posix() in source_entries for path in DIAGNOSTIC_SENTINELS):
        raise ValueError("WP-1050 source already contains an actor A/B sentinel")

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
        for relative, payload in DIAGNOSTIC_SENTINELS.items():
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(payload)

        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        expected_files = int(source_result["stage_files"]) + len(
            DIAGNOSTIC_SENTINELS
        )
        if stage_files != expected_files:
            raise AssertionError("WP-1050 stage file count drifted")
        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries.update(
            {
                relative.as_posix(): hashlib.sha256(payload).hexdigest()
                for relative, payload in DIAGNOSTIC_SENTINELS.items()
            }
        )
        if output_entries != expected_entries:
            raise AssertionError(
                "WP-1050 differs from WP1049 beyond four actor A/B sentinels"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1050",
            "purpose": (
                "ordinary exterior TES3MP actor present-versus-suppressed "
                "framebuffer proof on the clean compact-key image"
            ),
            "source_work_package": "WP-1049",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "source_files": source_result["stage_files"],
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "eboot_sha256": EBOOT_SHA256,
            "exact_clean_wp1049_eboot_reused": True,
            "compact_quaternion_keys_retained": True,
            "deep_trace_sentinels_present": False,
            "only_payload_changes_from_wp1049": [
                path.as_posix() for path in DIAGNOSTIC_SENTINELS
            ],
            "explicit_session_selector": "tes3mp",
            "exterior_confirmed_anchor_required": True,
            "ordinary_actor_raster_state": True,
            "ordinary_actor_source_texture": True,
            "ordinary_actor_material_and_lighting": True,
            "actor_present_then_exact_actor_suppressed": True,
            "owner_content_linked_not_copied": True,
            "owned_content": owned,
            "payload_manifest_excludes_game_content": True,
            "distributable": False,
            "rpcs3_only": True,
            "physical_hardware_target": False,
            "physical_ps3_evidence": False,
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
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT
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
