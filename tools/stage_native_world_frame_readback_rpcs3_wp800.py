#!/usr/bin/env python3
"""Stage WP-800 legal geometry with one native-frame readback sentinel."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import stage_native_world_presentation_rpcs3_wp795 as stage_wp795


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp800-v1.31-native-world-readback-rpcs3"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts" / "diagnostics" / "wp800-native-world-frame-readback-rpcs3"
)
EXPECTED_EBOOT_BYTES = 18_568_384
EXPECTED_EBOOT_SHA256 = (
    "7b8c0b6ae9af2ce8ca9dc211ab3bb5787e8acb1e40bcecbdaf8b1941e3866895"
)
EXPECTED_SOURCE_FILES = 353
READBACK_SENTINEL_PATH = "USRDIR/openmw/wp800-native-world-readback.enabled"
READBACK_SENTINEL_DATA = b"OPENMW_PS3_WP800_NATIVE_WORLD_READBACK=1\n"
READBACK_SENTINEL_SHA256 = (
    "991a3aaa55342a59d202231fd94a7f55269a4adc37f4127bccce5e621e42716f"
)
CONFIG_MARKER = "# WP-800 RPCS3-only native-world frame-readback diagnostic."
CONFIG_SUFFIX = (
    stage_wp795.CONFIG_SUFFIX.replace(stage_wp795.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP795", "OpenMW PS3 WP800")
)


def build_stage(source_stage: Path, output_root: Path, force: bool) -> dict[str, object]:
    stage_wp790 = stage_wp795.stage_wp790
    stage_wp785 = stage_wp790.stage_wp785
    if hashlib.sha256(READBACK_SENTINEL_DATA).hexdigest() != READBACK_SENTINEL_SHA256:
        raise AssertionError("WP-800 readback sentinel drifted")
    return stage_wp795.stage_wp770.build_stage(
        source_stage,
        output_root,
        force,
        work_package="WP-800",
        purpose="RPCS3 legal triangle native-world framebuffer readback diagnostic",
        config_suffix=CONFIG_SUFFIX,
        config_marker=CONFIG_MARKER,
        fixture_data=stage_wp785.FIXTURE_DATA,
        expected_fixture_sha256=stage_wp785.EXPECTED_FIXTURE_SHA256,
        expected_eboot_sha256=EXPECTED_EBOOT_SHA256,
        expected_source_files=EXPECTED_SOURCE_FILES,
        additional_files={
            "USRDIR/smoke/meshes/base_anim.nif": (
                stage_wp785.stage_wp780.stage_wp775.SKELETON_DATA
            ),
            "USRDIR/smoke/meshes/xbase_anim.1st.nif": (
                stage_wp785.stage_wp780.stage_wp775.SKELETON_DATA
            ),
            "USRDIR/smoke/meshes/openmw_ps3_triangle.nif": stage_wp785.TRIANGLE_DATA,
            "USRDIR/smoke/textures/openmw_ps3_triangle.dds": stage_wp785.DDS_DATA,
            "USRDIR/config/openmw/settings.cfg": stage_wp785.SHADOW_SETTINGS_DATA,
            READBACK_SENTINEL_PATH: READBACK_SENTINEL_DATA,
        },
        result_extra={
            "diagnostic_cell": (
                stage_wp785.stage_wp780.stage_wp775.create_minimal_omwgame.DIAGNOSTIC_CELL_NAME
            ),
            "diagnostic_cell_kind": "interior with one generated static",
            "start_cell_configured": True,
            "skip_menu": True,
            "new_game_sequence": False,
            "cell_references": 1,
            "static_id": (
                stage_wp785.stage_wp780.stage_wp775.create_minimal_omwgame.DIAGNOSTIC_STATIC_ID
            ),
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
            "tes3mp_host": stage_wp790.TES3MP_HARDWARE_HOST,
            "tes3mp_port": stage_wp790.TES3MP_HARDWARE_PORT,
            "readback_sentinel": READBACK_SENTINEL_PATH,
            "readback_sentinel_sha256": READBACK_SENTINEL_SHA256,
            "native_world_marker": (
                "/dev_hdd0/tmp/openmw_ps3_wp790_native_world_active.txt"
            ),
            "native_world_present_trace": (
                "/dev_hdd0/tmp/openmw_ps3_wp795_native_world_present_trace.txt"
            ),
            "native_world_readback_marker": (
                "/dev_hdd0/tmp/openmw_ps3_wp800_native_world_readback.txt"
            ),
            "native_world_frame": (
                "/dev_hdd0/tmp/openmw_ps3_wp800_native_world_frame.ppm"
            ),
            "hardware_test_target": False,
            "rpcs3_only": True,
            "bethesda_or_third_party_content": False,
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
