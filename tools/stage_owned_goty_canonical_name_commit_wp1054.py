#!/usr/bin/env python3
"""Stage the WP1054 diagnostic proof of canonical single-player name commit."""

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
    "artifacts/diagnostics/wp1053-owned-goty-canonical-chargen-rpcs3-v3"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1054-owned-goty-canonical-name-commit-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1054-canonical-name-nativepack-v1"
SOURCE_RESULT_SHA256 = (
    "c82be21624db6a871586cb589b27a7028ec81533e0d74879d5489ba4bc803f7a"
)
SOURCE_MANIFEST_SHA256 = (
    "3af7cc5152d0a06c3c090938c609fd7183723018d92b31af990b0ae0b42badf7"
)
EBOOT_SHA256 = (
    "90ea9300bdd6fdcb1c015fa13913dbdfcaf163087e78bdeb6b17795a97c5e9a3"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL_PATH = Path("USRDIR/openmw/wp1054-canonical-name-commit.enabled")
ACCEPTED_WORLD_ROOT = ROOT / (
    "reports/runtime/wp1053-owned-goty-canonical-chargen-rpcs3-0003"
)
ACCEPTED_WORLD_RESULT_SHA256 = (
    "d75d5642ac478ed378029db786f666c78835b5980481ed9a339e3c93260e26bf"
)
ACCEPTED_WORLD_TTY_SHA256 = (
    "6c6327b9c61fe211231d57f28def2bbdcbd4f441ecaaa3db1a93f5d2b9d72ab3"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    if sha256_file(source_result) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1054 source result drifted")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1054 source manifest drifted")
    if sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-1054 EBOOT drifted")
    accepted_world_result_path = (ACCEPTED_WORLD_ROOT / "result.json").resolve(
        strict=True
    )
    accepted_world_tty_path = (ACCEPTED_WORLD_ROOT / "TTY.log").resolve(strict=True)
    if sha256_file(accepted_world_result_path) != ACCEPTED_WORLD_RESULT_SHA256:
        raise ValueError("WP-1054 inherited visible-world result drifted")
    if sha256_file(accepted_world_tty_path) != ACCEPTED_WORLD_TTY_SHA256:
        raise ValueError("WP-1054 inherited visible-world TTY drifted")
    accepted_world = json.loads(
        accepted_world_result_path.read_text(encoding="utf-8-sig")
    )
    if not (
        accepted_world["passed"]
        and accepted_world["wp1053_gate_passed"]
        and accepted_world["owned_goty_visible_world_gate_passed"]
        and accepted_world["native_world_readback_passed"]
        and accepted_world["wp1053_osk_open_failed_count"] == 0
    ):
        raise ValueError("WP-1054 inherited visible-world contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 372:
        raise ValueError("WP-1054 source file count drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1054 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1054 source file drifted: {relative}")

    config = (source_stage / stage_wp1052.CONFIG_PATH).read_text(encoding="utf-8")
    if "skip-menu=true" not in config or "new-game=true" not in config:
        raise ValueError("WP-1054 source is not canonical New Game")
    if "start=" in config:
        raise ValueError("WP-1054 source retained a forced cell")
    if (source_stage / "USRDIR/openmw/session-mode.txt").read_bytes() != b"single-player\n":
        raise ValueError("WP-1054 source is not explicitly single-player")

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
        (stage / SENTINEL_PATH).write_bytes(b"wp1054-canonical-name-commit-v1\n")

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        if stage_files != 373:
            raise AssertionError("WP-1054 stage file count drifted")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1054",
            "purpose": "diagnostic proof that canonical single-player commits a nonempty name after the real PS3 OSK lifecycle",
            "source_checkpoint": "9421ced+WP1054",
            "source_work_package": "WP-1053",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "source_files": 372,
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "eboot_bytes": (stage / EBOOT_PATH).stat().st_size,
            "eboot_sha256": EBOOT_SHA256,
            "explicit_session_selector": "single-player",
            "network_layer_expected": False,
            "forced_start_cell_present": False,
            "skip_main_menu": True,
            "normal_new_game_sequence": True,
            "early_osk_container_reservation_expected": True,
            "osk_container_bytes": 2 * 1024 * 1024,
            "diagnostic_name_commit_enabled": True,
            "diagnostic_name_bytes": 7,
            "normal_osk_input_precedes_diagnostic_fallback": True,
            "name_stage_advancement_expected": True,
            "inherited_visible_world_evidence": (
                "reports/runtime/wp1053-owned-goty-canonical-chargen-rpcs3-0003"
            ),
            "inherited_visible_world_result_sha256": ACCEPTED_WORLD_RESULT_SHA256,
            "inherited_visible_world_tty_sha256": ACCEPTED_WORLD_TTY_SHA256,
            "inherited_visible_world_gate_passed": True,
            "race_dialog_expected_without_player_movement": False,
            "character_creation_completion_expected": False,
            "owner_content_linked_not_copied": True,
            "owned_content": owned,
            "payload_manifest_excludes_game_content": True,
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
