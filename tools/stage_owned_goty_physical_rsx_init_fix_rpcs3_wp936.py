#!/usr/bin/env python3
"""Stage the WP-936 mono RSX initialization fix with owned GOTY data for RPCS3."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp860
import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sound_rpcs3_wp865 as stage_wp870


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp936-physical-rsx-init-runtime/EBOOT.BIN"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp936-owned-goty-physical-rsx-init-fix-rpcs3"
EBOOT_SHA256 = "f94e77a2c27b1595d86ba5d2a1f3fae5d7e7a224bb98829b021175eca17d48f5"
SESSION_SELECTOR_PATH = Path("USRDIR/openmw/session-mode.txt")
EXPECTED_ENABLED_SENTINELS = {
    "wp800-native-world-readback.enabled",
    "wp810-content-memory.enabled",
    "wp894-single-player.enabled",
}
CONFIG_MARKER = "# WP-936 physical RSX initialization fix RPCS3 gate."
CONFIG_SUFFIX = (
    stage_wp870.CONFIG_SUFFIX.replace(stage_wp870.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP870", "OpenMW PS3 WP936")
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = source_stage.resolve(strict=True)
    eboot = eboot.resolve(strict=True)
    data_root = data_root.resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    source_entries = stage_wp895.validate_source(source_stage)
    if sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-936 EBOOT drifted")

    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() and not force:
        raise FileExistsError(f"WP-936 output already exists: {output_root}")
    for path in (building, output_root if force else None):
        if path is not None and path.exists():
            stage_wp860._remove_output_tree(path)
    building.mkdir(parents=True)
    free_source = building / "free-source"
    try:
        source_files = stage_wp895.create_free_source(
            source_stage, source_entries, eboot, free_source, True
        )
        expected_source_files = stage_wp895.EXPECTED_SOURCE_FILES + 1
        if source_files != expected_source_files:
            raise AssertionError(f"WP-936 free-source count drifted: {source_files}")
        staged = stage_wp860.build_stage(
            free_source / "stage",
            building / "payload",
            data_root,
            profile_path,
            reference_audit_path,
            False,
            config_suffix=CONFIG_SUFFIX,
            config_marker=CONFIG_MARKER,
            settings_profile=stage_wp870.PS3_SOUND_FLOOR_SETTINGS,
            work_package="WP-936",
            purpose="owner-only GOTY mono RSX initialization fix and cabin visibility gate",
            source_work_package="WP-933 repaired ordinary single-player runtime",
            expected_eboot_sha256=EBOOT_SHA256,
            sound_enabled=True,
            sound_disable_scope=None,
            disable_idle_vanity=True,
            additional_sentinel_files={SESSION_SELECTOR_PATH: b"single-player\n"},
            expected_source_files=expected_source_files,
            expected_free_stage_files=stage_wp860.EXPECTED_FREE_STAGE_FILES + 1,
            result_metadata={
                "expected_session_mode": "SinglePlayer",
                "explicit_session_selector": "single-player",
                "mono_eye_targets_skipped": True,
                "mono_local_rsx_bytes_avoided": 14745600,
                "durable_rsx_initialization_trace": (
                    "/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt"
                ),
                "diagnostic_draw_or_shader_sentinel_present": False,
            },
        )
        payload_root = building / "payload"
        for child in tuple(payload_root.iterdir()):
            os.replace(child, building / child.name)
        payload_root.rmdir()
        shutil.rmtree(free_source)

        manifest_entries = stage_wp770.parse_manifest(building / "PAYLOAD-SHA256SUMS")
        if any(
            relative.suffix.casefold() in {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
            for _, relative in manifest_entries
        ):
            raise AssertionError("WP-936 payload manifest contains game content")
        enabled_sentinels = {
            path.name for path in (building / "stage/USRDIR/openmw").glob("*.enabled")
        }
        if enabled_sentinels != EXPECTED_ENABLED_SENTINELS:
            raise AssertionError("WP-936 sentinel set drifted: " + ", ".join(sorted(enabled_sentinels)))
        selector = building / "stage" / SESSION_SELECTOR_PATH
        if selector.read_bytes() != b"single-player\n":
            raise AssertionError("WP-936 explicit session selector drifted")

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-936",
            "purpose": "physical RSX initialization fix RPCS3 gate",
            "source_checkpoint": "1c1ae76",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": staged["eboot_bytes"],
            "stage": "stage",
            "stage_files": staged["free_stage_files"],
            "payload_manifest_sha256": sha256_file(building / "PAYLOAD-SHA256SUMS"),
            "owner_content_linked_not_copied": True,
            "payload_manifest_excludes_game_content": True,
            "contains_bethesda_content_at_runtime": True,
            "distributable": False,
            "rpcs3_only": True,
            "physical_hardware_target": False,
            "expected_session_mode": "SinglePlayer",
            "explicit_session_selector": selector.read_text(encoding="utf-8").strip(),
            "mono_eye_targets_skipped": True,
            "mono_local_rsx_bytes_avoided": 14745600,
            "enabled_sentinels": sorted(enabled_sentinels),
            "diagnostic_draw_or_shader_sentinel_present": False,
            "owned_content_tree_sha256": staged["owned_content"]["tree_sha256"],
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
            stage_wp860._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage, args.eboot, args.output_root, args.data_root,
        args.profile, args.reference_audit, args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
