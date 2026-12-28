#!/usr/bin/env python3
"""Stage the owner-only WP969 terrain-blend contract RPCS3 diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_adopted_video_handoff_rpcs3_wp938 as stage_wp938
import stage_owned_goty_expansion_cell_rpcs3_wp958 as stage_wp958
import stage_owned_goty_graphics_quality_rpcs3_wp957 as stage_wp957
import stage_owned_goty_session_visible_world_wp895 as stage_wp895


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp969-terrain-blend-contract-nativepack-v3/EBOOT.BIN"
)
EBOOT_SHA256 = "d440131867cd6cded095d9bfc417ac63ec870b83fff5dd0b6d60441b08246d04"
LINKED_ELF_SHA256 = (
    "f37576176d33286ec712d3d8c4e466c1961cc2fcd6d77169cb246da8034f1706"
)
CONFIG_MARKER = "# WP-969 terrain-blend contract RPCS3 diagnostic."
INITIAL_MASTER = "Morrowind.esm"
INITIAL_CELL = "Unknown Shipwreck, Cabin"
DOOR_SENTINEL = Path("USRDIR/openmw/wp961-door-activation.enabled")
GAMEPLAY_PRESENTATION_SENTINEL = Path(
    "USRDIR/openmw/wp888-gameplay-motion.enabled"
)
ENVIRONMENT_CENSUS_SENTINEL = Path(
    "USRDIR/openmw/wp967-environment-census.enabled"
)
SKY_ROUTE_SENTINEL = Path("USRDIR/openmw/wp967-route-sky.enabled")
TERRAIN_ROUTE_SENTINEL = Path("USRDIR/openmw/wp967-route-terrain.enabled")
TERRAIN_BASE_OPAQUE_SENTINEL = Path(
    "USRDIR/openmw/wp968-terrain-base-opaque.enabled"
)
TERRAIN_BLEND_CONTRACT_SENTINEL = Path(
    "USRDIR/openmw/wp969-terrain-blend-contract.enabled"
)
TERRAIN_BLEND_NATIVE_SENTINEL = Path(
    "USRDIR/openmw/wp970-terrain-blend-native.enabled"
)
ROUTE_MODES = ("combined",)


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    mode: str,
    force: bool,
    *,
    work_package: str = "WP-969",
    config_marker: str = CONFIG_MARKER,
    config_title: str = "OpenMW PS3 WP-969 terrain blend contract",
    expected_eboot_sha256: str = EBOOT_SHA256,
    linked_elf_sha256: str = LINKED_ELF_SHA256,
    source_work_package: str = "WP-968 accepted dedicated opaque terrain-base program",
    source_checkpoint: str = "401d030+WP969-terrain-blend-contract",
    accepted_baseline_evidence: str = (
        "reports/runtime/wp968-terrain-base-opaque-rpcs3-0004"
    ),
    result_purpose: str | None = None,
    native_submission_enabled: bool = False,
    extra_result_metadata: dict[str, object] | None = None,
    additional_sentinel_files: dict[Path, bytes] | None = None,
    route_sky_enabled: bool | None = None,
) -> dict[str, object]:
    if mode not in ROUTE_MODES:
        raise ValueError(f"Unsupported WP-969 route mode: {mode}")
    sky_route_enabled = (
        mode in ("sky-only", "combined")
        if route_sky_enabled is None
        else route_sky_enabled
    )
    terrain_route_enabled = mode in ("terrain-only", "combined")
    initial = stage_wp958.read_cell_metadata(
        data_root / INITIAL_MASTER, INITIAL_CELL
    )
    expected_initial = {
        "flags": 1,
        "record_bytes": 633,
        "reference_count": 7,
    }
    if initial != expected_initial:
        raise ValueError(f"WP-969 initial cabin drifted: {initial}")

    config_suffix = (
        stage_wp957.CONFIG_SUFFIX.replace(stage_wp957.CONFIG_MARKER, config_marker)
        .replace("OpenMW PS3 WP-957", config_title)
    )
    if f"start={INITIAL_CELL}" not in config_suffix:
        raise AssertionError("WP-969 must begin in the ordinary shipwreck cabin")

    result = stage_wp938.build_stage(
        source_stage,
        eboot,
        output_root,
        data_root,
        profile_path,
        reference_audit_path,
        force,
        work_package=work_package,
        purpose=(
            "owner-only PS3 native terrain-blend submission diagnostic"
            if native_submission_enabled else
            "owner-only PS3 terrain-blend program/state boundary diagnostic"
        ),
        source_work_package=source_work_package,
        source_checkpoint=source_checkpoint,
        expected_eboot_sha256=expected_eboot_sha256,
        config_suffix=config_suffix,
        config_marker=config_marker,
        result_purpose=result_purpose or (
            "ordinary OpenMW A_Activate travel to exterior cell (16,4), "
            "native sky and terrain routing with the terrain base retained and "
            "only the first blend layer exposed to the finite-shader mapper "
            + ("and submitted through its exact two-texture additive RSX contract"
               if native_submission_enabled else
               "while remaining fail-closed before RSX submission")
        ),
        extra_result_metadata={
            "initial_master": INITIAL_MASTER,
            "initial_cell": INITIAL_CELL,
            "initial_cell_flags": initial["flags"],
            "initial_cell_record_bytes": initial["record_bytes"],
            "initial_cell_reference_count": initial["reference_count"],
            "input_device": "DualShock3",
            "input_route": "SDL controller A -> ControllerManager -> A_Activate",
            "input_device_id": 1,
            "input_button": "a",
            "openmw_action": "A_Activate",
            "openmw_action_id": 9,
            "focused_object_must_be_teleport_door": True,
            "destination_must_be_exterior": True,
            "ps3_exterior_active_grid_radius": 0,
            "departed_interior_resource_cache_trim": True,
            "desktop_exterior_active_grid_unchanged": True,
            "low_memory_exterior_preload_suppression": True,
            "low_memory_exterior_preload_reserve_bytes": 24 * 1024 * 1024,
            "low_memory_region_sound_suppression": True,
            "low_memory_region_sound_reserve_bytes": 24 * 1024 * 1024,
            "exploration_music_remains_enabled": True,
            "native_readback_retained_for_transition": True,
            "native_readback_retained_bytes": 1024 * 1024,
            "ps3_terrain_render_bin": "OpenMWPS3WorldBin",
            "ps3_terrain_base_bin": 0,
            "ps3_terrain_blend_bin": 1,
            "ps3_sky_render_bin": "OpenMWPS3WorldBin",
            "ps3_sky_bin": -1,
            "native_descendant_matching_callbacks_accepted": True,
            "desktop_render_bin_types_unchanged": True,
            "environment_census_mode": mode,
            "route_sky_natively": sky_route_enabled,
            "route_terrain_natively": terrain_route_enabled,
            "terrain_base_opaque_diagnostic": True,
            "terrain_base_blending_enabled": False,
            "terrain_base_blendmap_enabled": False,
            "terrain_blend_contract_diagnostic": not native_submission_enabled,
            "terrain_blend_native_diagnostic": native_submission_enabled,
            "terrain_blend_selected_layer": 1,
            "terrain_blend_selected_blend_advertised": True,
            "terrain_blend_selected_original_blend_func": "src_alpha_one",
            "terrain_blend_selected_original_depth_func": "equal",
            "terrain_blend_selected_blendmap_unit": 1,
            "terrain_blend_selected_submission_enabled": native_submission_enabled,
            "terrain_blend_other_layers_unchanged": True,
            "accepted_baseline_evidence": accepted_baseline_evidence,
            "direct_player_position_write": False,
            "direct_teleport": False,
            "engine_console_used": False,
            "post_transition_readback": (
                "/dev_hdd0/tmp/openmw_ps3_wp961_door_transition_frame.ppm"
            ),
            "gameplay_presentation_trace_enabled": True,
            "diagnostic_automation_compiled": True,
            "diagnostic_automation_release_default": False,
            "linked_elf_sha256": linked_elf_sha256,
            "physical_ps3_evidence": False,
            **(extra_result_metadata or {}),
        },
        additional_sentinel_files={
            stage_wp957.DEFAULTS_SENTINEL: (
                b"WP-954 direct fopen-backed defaults.bin validation.\n"
            ),
            stage_wp957.QUALITY_SENTINEL: (
                b"WP-957 balanced graphics-quality runtime validation.\n"
            ),
            GAMEPLAY_PRESENTATION_SENTINEL: (
                b"WP-961 post-door gameplay presentation validation.\n"
            ),
            DOOR_SENTINEL: b"WP-961 controller-driven door activation diagnostic.\n",
            ENVIRONMENT_CENSUS_SENTINEL: (
                b"WP-969 retains the WP-967 environment-route census.\n"
            ),
            **(
                {SKY_ROUTE_SENTINEL: b"WP-969 route sky natively.\n"}
                if sky_route_enabled else {}
            ),
            **(
                {TERRAIN_ROUTE_SENTINEL: b"WP-969 route terrain natively.\n"}
                if terrain_route_enabled else {}
            ),
            TERRAIN_BASE_OPAQUE_SENTINEL: (
                b"WP-969 retains the accepted WP-968 opaque terrain base.\n"
            ),
            **({
                TERRAIN_BLEND_NATIVE_SENTINEL: (
                    b"WP-970 submits only the exact first terrain blend layer.\n"
                )
            } if native_submission_enabled else {
                TERRAIN_BLEND_CONTRACT_SENTINEL: (
                    b"WP-969 exposes only the first blend layer to exact "
                    b"fail-closed mapping.\n"
                )
            }),
            **(additional_sentinel_files or {}),
        },
    )
    if not result["owner_content_linked_not_copied"]:
        raise AssertionError("WP-969 owner content was not linked")
    if not result["payload_manifest_excludes_game_content"]:
        raise AssertionError("WP-969 payload manifest contains game content")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-stage", type=Path, default=stage_wp895.DEFAULT_SOURCE_STAGE
    )
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--mode", choices=ROUTE_MODES, required=True)
    parser.add_argument("--output-root", type=Path)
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
        args.output_root or (
            ROOT / "artifacts/diagnostics"
            / "wp969-owned-goty-terrain-blend-contract-rpcs3-v3"
        ),
        args.data_root,
        args.profile,
        args.reference_audit,
        args.mode,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
