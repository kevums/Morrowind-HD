#!/usr/bin/env python3
"""Stage the WP-785 native-world EBOOT with one legal generated triangle."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import create_minimal_dds_white
import create_minimal_nif_triangle
import stage_material_bypass_rpcs3_wp780 as stage_wp780
import stage_minimal_content_rpcs3_wp770 as stage_wp770


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp785-v1.28-native-world-alias-rpcs3"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = ROOT / "artifacts" / "diagnostics" / "wp785-triangle-cell-rpcs3"
EXPECTED_EBOOT_BYTES = 18_562_832
EXPECTED_EBOOT_SHA256 = (
    "9ca3615aa449eddc2d8343de6cb619d9c2873569734bb80d3a974ab50dd60fdd"
)
EXPECTED_SOURCE_FILES = 353
SHADOW_SETTINGS_DATA = b"""[Shadows]
enable shadows = true
number of shadow maps = 3
shadow map resolution = 256
object shadows = true
"""
EXPECTED_SHADOW_SETTINGS_SHA256 = (
    "200d21310d9f4be2127ff4b3f61f35bc4e68c4dde11908ce76c842346e437bd9"
)
CONFIG_MARKER = "# WP-785 RPCS3-only legal triangle-cell diagnostic."
CONFIG_SUFFIX = (
    stage_wp780.CONFIG_SUFFIX.replace(stage_wp780.CONFIG_MARKER, CONFIG_MARKER)
    .replace("WP780", "WP785")
)


def build_fixture() -> bytes:
    data = stage_wp780.stage_wp775.create_minimal_omwgame.build_minimal_omwgame(
        "OpenMW PS3",
        "Legal triangle-cell diagnostic; no Bethesda content.",
        include_empty_cell=True,
        include_diagnostic_geometry=True,
    )
    parsed = stage_wp780.stage_wp775.create_minimal_omwgame.parse_minimal_omwgame(
        data
    )
    if parsed.cell_reference_count != 1:
        raise AssertionError("triangle-cell fixture did not self-parse")
    return data


EXPECTED_FIXTURE_BYTES = 5355
EXPECTED_FIXTURE_SHA256 = (
    "173cdb9868280773f9505f260ce27db8e43605caa1ac525cc72059c3536ec48c"
)
FIXTURE_DATA = build_fixture()
if len(FIXTURE_DATA) != EXPECTED_FIXTURE_BYTES:
    raise AssertionError("triangle-cell fixture size drifted")
if hashlib.sha256(FIXTURE_DATA).hexdigest() != EXPECTED_FIXTURE_SHA256:
    raise AssertionError("triangle-cell fixture golden hash drifted")

TRIANGLE_DATA = create_minimal_nif_triangle.build_minimal_nif_triangle()
create_minimal_nif_triangle.parse_minimal_nif_triangle(TRIANGLE_DATA)
EXPECTED_TRIANGLE_BYTES = 582
EXPECTED_TRIANGLE_SHA256 = (
    "417d0fcc6e8ff1a0ac2b290aa1850d181164a168baba12edf10e4ec0c0da373d"
)
if len(TRIANGLE_DATA) != EXPECTED_TRIANGLE_BYTES:
    raise AssertionError("triangle NIF size drifted")
if hashlib.sha256(TRIANGLE_DATA).hexdigest() != EXPECTED_TRIANGLE_SHA256:
    raise AssertionError("triangle NIF golden hash drifted")

DDS_DATA = create_minimal_dds_white.build_minimal_dds_white()
create_minimal_dds_white.parse_minimal_dds_white(DDS_DATA)
EXPECTED_DDS_BYTES = 144
EXPECTED_DDS_SHA256 = (
    "39c4e60fad6ec9227d7e7ca0230753e21eb74e2aa01c6a4bc170ea4bf8834267"
)
if len(DDS_DATA) != EXPECTED_DDS_BYTES:
    raise AssertionError("triangle DDS size drifted")
if hashlib.sha256(DDS_DATA).hexdigest() != EXPECTED_DDS_SHA256:
    raise AssertionError("triangle DDS golden hash drifted")


def build_stage(source_stage: Path, output_root: Path, force: bool) -> dict[str, object]:
    return stage_wp770.build_stage(
        source_stage,
        output_root,
        force,
        work_package="WP-785",
        purpose="RPCS3 legal triangle-cell native world diagnostic",
        config_suffix=CONFIG_SUFFIX,
        config_marker=CONFIG_MARKER,
        fixture_data=FIXTURE_DATA,
        expected_fixture_sha256=EXPECTED_FIXTURE_SHA256,
        expected_eboot_sha256=EXPECTED_EBOOT_SHA256,
        expected_source_files=EXPECTED_SOURCE_FILES,
        additional_files={
            "USRDIR/smoke/meshes/base_anim.nif": (
                stage_wp780.stage_wp775.SKELETON_DATA
            ),
            "USRDIR/smoke/meshes/xbase_anim.1st.nif": (
                stage_wp780.stage_wp775.SKELETON_DATA
            ),
            "USRDIR/smoke/meshes/openmw_ps3_triangle.nif": TRIANGLE_DATA,
            "USRDIR/smoke/textures/openmw_ps3_triangle.dds": DDS_DATA,
            "USRDIR/config/openmw/settings.cfg": SHADOW_SETTINGS_DATA,
        },
        result_extra={
            "diagnostic_cell": (
                stage_wp780.stage_wp775.create_minimal_omwgame.DIAGNOSTIC_CELL_NAME
            ),
            "diagnostic_cell_kind": "interior with one generated static",
            "start_cell_configured": True,
            "skip_menu": True,
            "new_game_sequence": False,
            "cell_references": 1,
            "static_id": (
                stage_wp780.stage_wp775.create_minimal_omwgame.DIAGNOSTIC_STATIC_ID
            ),
            "triangle": "USRDIR/smoke/meshes/openmw_ps3_triangle.nif",
            "triangle_bytes": EXPECTED_TRIANGLE_BYTES,
            "triangle_sha256": EXPECTED_TRIANGLE_SHA256,
            "texture": "USRDIR/smoke/textures/openmw_ps3_triangle.dds",
            "texture_bytes": EXPECTED_DDS_BYTES,
            "texture_sha256": EXPECTED_DDS_SHA256,
            "shadow_settings": "USRDIR/config/openmw/settings.cfg",
            "shadow_settings_sha256": EXPECTED_SHADOW_SETTINGS_SHA256,
            "shadows_enabled": True,
            "shadow_maps": 3,
            "shadow_map_resolution": 256,
            "vertices": 3,
            "triangles": 1,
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
