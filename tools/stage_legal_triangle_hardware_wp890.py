#!/usr/bin/env python3
"""Stage the current runtime with the legal triangle for physical PS3 testing."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_legal_triangle_hardware_wp790 as stage_wp790
import stage_minimal_content_rpcs3_wp770 as stage_wp770


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp890-v1.70-hardware-visible-world-runtime"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts" / "diagnostics" / "wp890-legal-triangle-hardware-rpcs3"
)
EXPECTED_EBOOT_BYTES = 18_586_800
EXPECTED_EBOOT_SHA256 = (
    "343dc3a9130081c5f8d391456c6fcadd2f329a8c7ce74a944b5e0dbe429979fd"
)
EXPECTED_SOURCE_FILES = 353
TES3MP_HARDWARE_HOST = "192.168.7.5"
TES3MP_HARDWARE_PORT = 25565
CONFIG_MARKER = "# WP-890 hardware visible-world legal triangle diagnostic."
CONFIG_SUFFIX = (
    stage_wp790.CONFIG_SUFFIX.replace(stage_wp790.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP790", "OpenMW PS3 WP890")
)


def build_stage(source_stage: Path, output_root: Path, force: bool) -> dict[str, object]:
    stage_wp785 = stage_wp790.stage_wp785
    stage_wp775 = stage_wp785.stage_wp780.stage_wp775
    return stage_wp770.build_stage(
        source_stage,
        output_root,
        force,
        work_package="WP-890",
        purpose="current-runtime physical PS3 visible-world legal triangle diagnostic",
        config_suffix=CONFIG_SUFFIX,
        config_marker=CONFIG_MARKER,
        fixture_data=stage_wp785.FIXTURE_DATA,
        expected_fixture_sha256=stage_wp785.EXPECTED_FIXTURE_SHA256,
        expected_eboot_sha256=EXPECTED_EBOOT_SHA256,
        expected_source_files=EXPECTED_SOURCE_FILES,
        additional_files={
            "USRDIR/smoke/meshes/base_anim.nif": stage_wp775.SKELETON_DATA,
            # The current PS3 first/third-person rebuild path preloads the matching
            # KF before it asks addAnimSource whether it contains usable tracks.
            # A geometry-free NIF is also a valid, deliberately empty KF container:
            # it parses successfully and preserves the diagnostic's no-animation
            # behavior without copying any Bethesda animation data.
            "USRDIR/smoke/meshes/base_anim.kf": stage_wp775.SKELETON_DATA,
            "USRDIR/smoke/meshes/xbase_anim.1st.nif": stage_wp775.SKELETON_DATA,
            "USRDIR/smoke/meshes/xbase_anim.1st.kf": stage_wp775.SKELETON_DATA,
            "USRDIR/smoke/meshes/openmw_ps3_triangle.nif": stage_wp785.TRIANGLE_DATA,
            "USRDIR/smoke/textures/openmw_ps3_triangle.dds": stage_wp785.DDS_DATA,
            "USRDIR/config/openmw/settings.cfg": stage_wp785.SHADOW_SETTINGS_DATA,
        },
        result_extra={
            "diagnostic_cell": stage_wp775.create_minimal_omwgame.DIAGNOSTIC_CELL_NAME,
            "diagnostic_cell_kind": "interior with one generated static",
            "start_cell_configured": True,
            "skip_menu": True,
            "new_game_sequence": False,
            "cell_references": 1,
            "static_id": stage_wp775.create_minimal_omwgame.DIAGNOSTIC_STATIC_ID,
            "triangle": "USRDIR/smoke/meshes/openmw_ps3_triangle.nif",
            "triangle_bytes": stage_wp785.EXPECTED_TRIANGLE_BYTES,
            "triangle_sha256": stage_wp785.EXPECTED_TRIANGLE_SHA256,
            "texture": "USRDIR/smoke/textures/openmw_ps3_triangle.dds",
            "texture_bytes": stage_wp785.EXPECTED_DDS_BYTES,
            "texture_sha256": stage_wp785.EXPECTED_DDS_SHA256,
            "shadow_settings": "USRDIR/config/openmw/settings.cfg",
            "shadow_settings_sha256": stage_wp785.EXPECTED_SHADOW_SETTINGS_SHA256,
            "shadows_enabled": True,
            "shadow_maps": 3,
            "shadow_map_resolution": 256,
            "vertices": 3,
            "triangles": 1,
            "tes3mp_host": TES3MP_HARDWARE_HOST,
            "tes3mp_port": TES3MP_HARDWARE_PORT,
            "native_world_marker": "/dev_hdd0/tmp/openmw_ps3_wp790_native_world_active.txt",
            "native_world_marker_name_is_legacy": True,
            "empty_animation_containers": [
                "USRDIR/smoke/meshes/base_anim.kf",
                "USRDIR/smoke/meshes/xbase_anim.1st.kf",
            ],
            "hardware_test_target": True,
            "bethesda_or_third_party_content": False,
            "base_package_required_first": False,
            "eboot_bytes": EXPECTED_EBOOT_BYTES,
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(args.source_stage, args.output_root, args.force)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
