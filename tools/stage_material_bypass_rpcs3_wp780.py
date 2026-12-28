#!/usr/bin/env python3
"""Stage the WP-780 Material bypass with the legal empty-cell fixture."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_empty_cell_rpcs3_wp775 as stage_wp775
import stage_minimal_content_rpcs3_wp770 as stage_wp770


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp780-v1.22-material-state-bypass-rpcs3"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts" / "diagnostics" / "wp780-material-bypass-rpcs3"
)
EXPECTED_EBOOT_BYTES = 18_561_776
EXPECTED_EBOOT_SHA256 = (
    "2138f0c8d78ed3de2877b69732e587a73c204e8f436400a31b9b9a469a7a3573"
)
EXPECTED_SOURCE_FILES = 353
CONFIG_MARKER = "# WP-780 RPCS3-only Material-state bypass diagnostic."
CONFIG_SUFFIX = (
    stage_wp775.CONFIG_SUFFIX.replace(stage_wp775.CONFIG_MARKER, CONFIG_MARKER)
    .replace("WP775", "WP780")
)


def build_stage(source_stage: Path, output_root: Path, force: bool) -> dict[str, object]:
    return stage_wp770.build_stage(
        source_stage,
        output_root,
        force,
        work_package="WP-780",
        purpose="RPCS3 legal empty-cell Material-state bypass diagnostic",
        config_suffix=CONFIG_SUFFIX,
        config_marker=CONFIG_MARKER,
        fixture_data=stage_wp775.FIXTURE_DATA,
        expected_fixture_sha256=stage_wp775.EXPECTED_FIXTURE_SHA256,
        expected_eboot_sha256=EXPECTED_EBOOT_SHA256,
        expected_source_files=EXPECTED_SOURCE_FILES,
        additional_files={
            "USRDIR/smoke/meshes/base_anim.nif": stage_wp775.SKELETON_DATA,
            "USRDIR/smoke/meshes/xbase_anim.1st.nif": stage_wp775.SKELETON_DATA,
        },
        result_extra={
            "diagnostic_cell": stage_wp775.create_minimal_omwgame.DIAGNOSTIC_CELL_NAME,
            "diagnostic_cell_kind": "empty interior",
            "start_cell_configured": True,
            "skip_menu": True,
            "new_game_sequence": False,
            "skeleton_geometry": False,
            "eboot_bytes": EXPECTED_EBOOT_BYTES,
            "material_apply_psl1ght_bypass": True,
            "legacy_vbo_vao_disabled": True,
            "legacy_vertex_attrib_dispatch_disabled": True,
            "material_apply_overlay": (
                "overlays/openscenegraph-3.6.5/"
                "wp585-native-osg-state-skip-legacy-apply.patch"
            ),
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
