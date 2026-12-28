#!/usr/bin/env python3
"""Stage the WP959 heavy Tribunal-cell insertion-memory diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_expansion_cell_rpcs3_wp958 as stage_wp958
import stage_owned_goty_graphics_quality_rpcs3_wp957 as stage_wp957
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = ROOT / (
    "artifacts/diagnostics/"
    "wp959-heavy-cell-no-speculative-worldspace-search-nativepack/EBOOT.BIN"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp959-owned-goty-heavy-cell-memory-rpcs3"
)
EBOOT_SHA256 = "f45b1ef849e7f17007e45eefea22a28d548243c905323b24fd426580a329d3db"
LINKED_ELF_SHA256 = "f1427b66a81876ffa2e2e62c87f3ed80c1af55e9fd5e1e6ce24351aaaf6a110a"
CONFIG_MARKER = "# WP-959 heavy-cell insertion-memory RPCS3 diagnostic."
TARGET_MASTER = "Tribunal.esm"
TARGET_CELL = "Mournhold, Royal Palace: Reception Area"
TRACE_SENTINEL = Path("USRDIR/openmw/wp959-heavy-cell-memory.enabled")


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    target = stage_wp958.read_cell_metadata(data_root / TARGET_MASTER, TARGET_CELL)
    if target != {"flags": 5, "record_bytes": 13672, "reference_count": 163}:
        raise ValueError(f"WP-959 heavy target drifted: {target}")

    config_suffix = (
        stage_wp957.CONFIG_SUFFIX.replace(stage_wp957.CONFIG_MARKER, CONFIG_MARKER)
        .replace("OpenMW PS3 WP-957", "OpenMW PS3 WP-959 heavy-cell-memory")
        .replace("start=Unknown Shipwreck, Cabin", f"start={TARGET_CELL}")
    )
    result = stage_wp938.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        force,
        work_package="WP-959",
        purpose="owner-only heavy Tribunal-cell insertion-memory RPCS3 diagnostic",
        source_work_package="WP-958 heavy-cell capacity boundary",
        source_checkpoint="cedccbf+WP959-heavy-cell-memory-policies+caller-telemetry",
        expected_eboot_sha256=EBOOT_SHA256,
        config_suffix=config_suffix,
        config_marker=CONFIG_MARKER,
        result_purpose="per-reference heavy-cell main-memory attribution",
        extra_result_metadata={
            "target_master": TARGET_MASTER,
            "target_cell": TARGET_CELL,
            "target_cell_flags": target["flags"],
            "target_cell_record_bytes": target["record_bytes"],
            "target_cell_reference_count": target["reference_count"],
            "scene_insertion_memory_telemetry_compiled": True,
            "scene_insertion_memory_telemetry_release_default": False,
            "interior_transition_cache_trim_compiled": True,
            "interior_transition_cache_trim_release_default": True,
            "bounded_secondary_beast_animation_policy_compiled": True,
            "bounded_secondary_beast_animation_reserve_bytes": 24 * 1024 * 1024,
            "streaming_global_get_all_compiled": True,
            "cell_load_caller_telemetry_compiled": True,
            "cell_load_caller_telemetry_release_default": False,
            "cell_lookup_caller_telemetry_compiled": True,
            "cell_lookup_caller_telemetry_release_default": False,
            "door_destination_metadata_only_compiled": True,
            "door_destination_metadata_only_release_default": True,
            "low_memory_teleport_door_preload_policy_compiled": True,
            "low_memory_teleport_door_preload_reserve_bytes": 24 * 1024 * 1024,
            "low_memory_teleport_door_preload_policy_release_default": True,
            "bounded_interior_worldspace_search_compiled": True,
            "bounded_interior_worldspace_search_reserve_bytes": 24 * 1024 * 1024,
            "bounded_interior_worldspace_search_release_default": True,
            "interior_worldspace_search_materializes_unloaded_cells": False,
            "linked_elf_sha256": LINKED_ELF_SHA256,
            "physical_ps3_evidence": False,
        },
        additional_sentinel_files={
            stage_wp957.DEFAULTS_SENTINEL: (
                b"WP-954 direct fopen-backed defaults.bin validation.\n"
            ),
            stage_wp957.QUALITY_SENTINEL: (
                b"WP-957 balanced graphics-quality runtime validation.\n"
            ),
            TRACE_SENTINEL: b"WP-959 heavy-cell insertion-memory diagnostic.\n",
        },
    )
    if not result["owner_content_linked_not_copied"]:
        raise AssertionError("WP-959 owner content was not linked")
    if not result["payload_manifest_excludes_game_content"]:
        raise AssertionError("WP-959 payload manifest contains game content")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp895.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=stage_wp895.DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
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
