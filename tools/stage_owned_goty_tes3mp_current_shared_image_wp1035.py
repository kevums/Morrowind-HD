#!/usr/bin/env python3
"""Restage the exact WP1028 shared image for a current TES3MP RPCS3 gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1028-owned-goty-cloud-finish-disabled-a8-rpcs3-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1035-owned-goty-tes3mp-current-shared-image-rpcs3-v1"
)
DEFAULT_PROFILE = ROOT / "config/content-profile-goty-hardware-v1.json"
DEFAULT_REFERENCE_AUDIT = (
    ROOT / "reports/content/wp630-local-goty-content-audit-v2.json"
)
SOURCE_RESULT_SHA256 = "8122a8c18961ed1e36070e6630f517048492a543195276e606cb52a87a4e36dc"
SOURCE_MANIFEST_SHA256 = "87ef73981f6829197f88a407eebd2f5bf8d816440959489fef26d72ca02aef47"
EBOOT_SHA256 = "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3"
CONFIG_SHA256 = "02688792c49a6eec49bc9a75d5a6d9f667fcf0aab7273dc8c1d293ef5df9014d"
EXPECTED_SOURCE_FILES = 385
EXPECTED_STAGE_FILES = 384
SESSION_SELECTOR = Path("USRDIR/openmw/session-mode.txt")
SESSION_DATA = b"tes3mp\n"
SINGLE_PLAYER_SENTINEL = Path("USRDIR/openmw/wp894-single-player.enabled")
EXPECTED_ENABLED_SENTINELS = {
    "wp1000-sky-native.enabled",
    "wp1003-cloud-contract.enabled",
    "wp1004-cloud-raster-candidates.enabled",
    "wp1025-main-display-a8.enabled",
    "wp800-native-world-readback.enabled",
    "wp810-content-memory.enabled",
    "wp888-gameplay-motion.enabled",
    "wp954-direct-defaults.enabled",
    "wp957-graphics-quality.enabled",
    "wp961-door-activation.enabled",
    "wp967-environment-census.enabled",
    "wp967-route-sky.enabled",
    "wp967-route-terrain.enabled",
    "wp968-terrain-base-opaque.enabled",
    "wp970-terrain-blend-native.enabled",
    "wp976-terrain-blend-second-layer.enabled",
    "wp978-terrain-blend-third-layer.enabled",
    "wp999-sky-leaf-contract.enabled",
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
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    if sha256_file(source_result_path) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1035 requires the exact accepted WP-1028 result")
    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if source_result.get("work_package") != "WP-1028":
        raise ValueError("WP-1028 source metadata drifted")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1035 requires the exact accepted WP-1028 manifest")
    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != EXPECTED_SOURCE_FILES:
        raise ValueError("WP-1028 source file count drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1028 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1028 source file drifted: {relative}")
    if sha256_file(source_stage / "USRDIR/EBOOT.BIN") != EBOOT_SHA256:
        raise ValueError("WP-1028 EBOOT drifted")
    if sha256_file(source_stage / "USRDIR/openmw/openmw.cfg") != CONFIG_SHA256:
        raise ValueError("WP-1028 OpenMW configuration drifted")
    if (source_stage / SESSION_SELECTOR).read_bytes() != b"single-player\n":
        raise ValueError("WP-1028 source selector drifted")
    if not (source_stage / SINGLE_PLAYER_SENTINEL).is_file():
        raise ValueError("WP-1028 source single-player sentinel is missing")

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
            if relative == SINGLE_PLAYER_SENTINEL:
                continue
            source = source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        (stage / SESSION_SELECTOR).write_bytes(SESSION_DATA)

        enabled_sentinels = {
            path.name for path in (stage / "USRDIR/openmw").glob("*.enabled")
        }
        if enabled_sentinels != EXPECTED_ENABLED_SENTINELS:
            raise AssertionError(
                "WP-1035 sentinel set drifted: "
                + ", ".join(sorted(enabled_sentinels))
            )
        if any(
            path.suffix.casefold()
            in {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
            for path in stage.rglob("*")
            if path.is_file()
        ):
            raise AssertionError("WP-1035 free stage contains game content")
        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        if stage_files != EXPECTED_STAGE_FILES:
            raise AssertionError(f"WP-1035 stage file count drifted: {stage_files}")

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = manifest_dict(source_manifest)
        expected_entries.pop(SINGLE_PLAYER_SENTINEL.as_posix())
        expected_entries[SESSION_SELECTOR.as_posix()] = hashlib.sha256(
            SESSION_DATA
        ).hexdigest()
        if output_entries != expected_entries:
            raise AssertionError(
                "WP-1035 stage differs from WP-1028 beyond the session selector"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1035",
            "purpose": (
                "exact current shared WP1028 engine image TES3MP "
                "start-to-visible-shipwreck-cabin RPCS3 gate"
            ),
            "source_checkpoint": "dc55cab",
            "source_work_package": "WP-1028",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "source_files": EXPECTED_SOURCE_FILES,
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "eboot_bytes": (stage / "USRDIR/EBOOT.BIN").stat().st_size,
            "eboot_sha256": EBOOT_SHA256,
            "config_sha256": CONFIG_SHA256,
            "explicit_session_selector": "tes3mp",
            "single_player_sentinel_present": False,
            "only_payload_changes_from_wp1028": [
                "replace USRDIR/openmw/session-mode.txt with tes3mp",
                "remove USRDIR/openmw/wp894-single-player.enabled",
            ],
            "enabled_sentinels": sorted(enabled_sentinels),
            "owner_content_linked_not_copied": True,
            "owned_content": owned,
            "payload_manifest_excludes_game_content": True,
            "initial_cell": "Unknown Shipwreck, Cabin",
            "initial_cell_flags": 1,
            "initial_cell_reference_count": 7,
            "tes3mp_host": "192.168.7.5",
            "tes3mp_port": 25565,
            "shared_engine_renderer_input_display_content_identical": True,
            "tes3mp_extra_session_network_layer": True,
            "production_behavior_changed": False,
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
