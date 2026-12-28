#!/usr/bin/env python3
"""Stage the WP-938 adopted video handoff repair with owned GOTY data for RPCS3."""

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
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp938-adopted-video-handoff-runtime/EBOOT.BIN"
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp938-owned-goty-adopted-video-handoff-rpcs3"
EBOOT_SHA256 = "f3f4fbd0d138b89ca89981c49c1ab6a03b984d122dd8b095bde05188fcbf4ed7"
SESSION_SELECTOR_PATH = Path("USRDIR/openmw/session-mode.txt")
EXPECTED_ENABLED_SENTINELS = {
    "wp800-native-world-readback.enabled",
    "wp810-content-memory.enabled",
    "wp894-single-player.enabled",
}
CONFIG_MARKER = "# WP-938 adopted video handoff repair RPCS3 gate."
CONFIG_SUFFIX = (
    stage_wp870.CONFIG_SUFFIX.replace(stage_wp870.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP870", "OpenMW PS3 WP938")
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
    *,
    work_package: str = "WP-938",
    purpose: str = "owner-only GOTY adopted video handoff repair and cabin visibility gate",
    source_work_package: str = "WP-937 physical video-configuration evidence",
    source_checkpoint: str = "91fb689",
    expected_eboot_sha256: str = EBOOT_SHA256,
    config_suffix: str = CONFIG_SUFFIX,
    config_marker: str = CONFIG_MARKER,
    result_purpose: str = "adopted video handoff repair RPCS3 gate",
    extra_result_metadata: dict[str, object] | None = None,
    additional_sentinel_files: dict[Path, bytes] | None = None,
) -> dict[str, object]:
    source_stage = source_stage.resolve(strict=True)
    eboot = eboot.resolve(strict=True)
    data_root = data_root.resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    source_entries = stage_wp895.validate_source(source_stage)
    if sha256_file(eboot) != expected_eboot_sha256:
        raise ValueError(f"{work_package} EBOOT drifted")

    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() and not force:
        raise FileExistsError(f"{work_package} output already exists: {output_root}")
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
            raise AssertionError(f"{work_package} free-source count drifted: {source_files}")
        result_metadata: dict[str, object] = {
            "expected_session_mode": "SinglePlayer",
            "explicit_session_selector": "single-player",
            "mono_eye_targets_skipped": True,
            "mono_local_rsx_bytes_avoided": 14745600,
            "durable_rsx_initialization_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt"
            ),
            "adopted_same_mode_retained_without_reconfigure": True,
            "adopted_changed_mode_configures_before_registration": True,
            "durable_video_transition_trace": "/dev_hdd0/tmp/openmw_ps3_wp938_video_transition_trace.txt",
            "diagnostic_draw_or_shader_sentinel_present": False,
        }
        if extra_result_metadata is not None:
            result_metadata.update(extra_result_metadata)
        variant_sentinels = additional_sentinel_files or {}
        staged = stage_wp860.build_stage(
            free_source / "stage",
            building / "payload",
            data_root,
            profile_path,
            reference_audit_path,
            False,
            config_suffix=config_suffix,
            config_marker=config_marker,
            settings_profile=stage_wp870.PS3_SOUND_FLOOR_SETTINGS,
            work_package=work_package,
            purpose=purpose,
            source_work_package=source_work_package,
            expected_eboot_sha256=expected_eboot_sha256,
            sound_enabled=True,
            sound_disable_scope=None,
            disable_idle_vanity=True,
            additional_sentinel_files={
                SESSION_SELECTOR_PATH: b"single-player\n",
                **variant_sentinels,
            },
            expected_source_files=expected_source_files,
            expected_free_stage_files=stage_wp860.EXPECTED_FREE_STAGE_FILES + 1,
            result_metadata=result_metadata,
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
            raise AssertionError(f"{work_package} payload manifest contains game content")
        enabled_sentinels = {
            path.name for path in (building / "stage/USRDIR/openmw").glob("*.enabled")
        }
        expected_enabled_sentinels = EXPECTED_ENABLED_SENTINELS | {
            path.name for path in variant_sentinels if path.suffix.casefold() == ".enabled"
        }
        if enabled_sentinels != expected_enabled_sentinels:
            raise AssertionError(f"{work_package} sentinel set drifted: " + ", ".join(sorted(enabled_sentinels)))
        selector = building / "stage" / SESSION_SELECTOR_PATH
        if selector.read_bytes() != b"single-player\n":
            raise AssertionError(f"{work_package} explicit session selector drifted")

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": work_package,
            "purpose": result_purpose,
            "source_checkpoint": source_checkpoint,
            "eboot_sha256": expected_eboot_sha256,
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
            "durable_rsx_initialization_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt"
            ),
            "adopted_same_mode_retained_without_reconfigure": True,
            "adopted_changed_mode_configures_before_registration": True,
            "durable_video_transition_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp938_video_transition_trace.txt"
            ),
            "enabled_sentinels": sorted(enabled_sentinels),
            "diagnostic_draw_or_shader_sentinel_present": False,
            "owned_content_tree_sha256": staged["owned_content"]["tree_sha256"],
        }
        if extra_result_metadata is not None:
            result.update(extra_result_metadata)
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
