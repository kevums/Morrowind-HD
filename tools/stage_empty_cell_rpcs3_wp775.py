#!/usr/bin/env python3
"""Stage the exact WP-760 EBOOT with a legal empty-cell diagnostic fixture."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import create_minimal_omwgame
import create_minimal_nif_skeleton
import stage_minimal_content_rpcs3_wp770 as stage_wp770


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = stage_wp770.DEFAULT_SOURCE_STAGE
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts" / "diagnostics" / "wp775-empty-cell-rpcs3"
)
CONFIG_MARKER = "# WP-775 RPCS3-only legal empty-cell diagnostic."
CONFIG_SUFFIX = f"""

{CONFIG_MARKER}
# The synthesized master contains no Bethesda or third-party content.
data="/app_home/smoke"
content=OpenMWPS3Smoke.omwgame
start={create_minimal_omwgame.DIAGNOSTIC_CELL_NAME}
skip-menu=true
new-game=false
tes3mp-host=127.0.0.1
tes3mp-port=25565
tes3mp-player-name=OpenMW PS3 WP775
tes3mp-password=blankpassword
tes3mp-data-file=Morrowind.esm|7B6AF5B9
tes3mp-data-file=Tribunal.esm|F481F334
tes3mp-data-file=Bloodmoon.esm|43DD2132
"""


def build_fixture() -> bytes:
    data = create_minimal_omwgame.build_minimal_omwgame(
        "OpenMW PS3",
        "Legal empty-cell diagnostic; no Bethesda content.",
        include_empty_cell=True,
    )
    parsed = create_minimal_omwgame.parse_minimal_omwgame(data)
    if parsed.cell_name != create_minimal_omwgame.DIAGNOSTIC_CELL_NAME:
        raise AssertionError("empty-cell fixture did not self-parse")
    return data


EXPECTED_FIXTURE_BYTES = 5207
EXPECTED_FIXTURE_SHA256 = (
    "9f2cd984c43e43d229f2a65f50456927bc4ca540903eae367ad34cd8fad5f7b4"
)
FIXTURE_DATA = build_fixture()
if len(FIXTURE_DATA) != EXPECTED_FIXTURE_BYTES:
    raise AssertionError(
        f"fixture size drifted: expected={EXPECTED_FIXTURE_BYTES} "
        f"actual={len(FIXTURE_DATA)}"
    )
if hashlib.sha256(FIXTURE_DATA).hexdigest() != EXPECTED_FIXTURE_SHA256:
    raise AssertionError("fixture golden hash drifted")

SKELETON_DATA = create_minimal_nif_skeleton.build_minimal_nif_skeleton()
create_minimal_nif_skeleton.parse_minimal_nif_skeleton(SKELETON_DATA)
EXPECTED_SKELETON_BYTES = 165
EXPECTED_SKELETON_SHA256 = (
    "70e63273a67554e901106f93de2b1eaffdb920942ccc8f094be914ac85057883"
)
if len(SKELETON_DATA) != EXPECTED_SKELETON_BYTES:
    raise AssertionError("skeleton golden size drifted")
if hashlib.sha256(SKELETON_DATA).hexdigest() != EXPECTED_SKELETON_SHA256:
    raise AssertionError("skeleton golden hash drifted")


def build_stage(source_stage: Path, output_root: Path, force: bool) -> dict[str, object]:
    return stage_wp770.build_stage(
        source_stage,
        output_root,
        force,
        work_package="WP-775",
        purpose="RPCS3-only legal empty-interior-cell activation diagnostic",
        config_suffix=CONFIG_SUFFIX,
        config_marker=CONFIG_MARKER,
        fixture_data=FIXTURE_DATA,
        expected_fixture_sha256=EXPECTED_FIXTURE_SHA256,
        additional_files={
            "USRDIR/smoke/meshes/base_anim.nif": SKELETON_DATA,
            "USRDIR/smoke/meshes/xbase_anim.1st.nif": SKELETON_DATA,
        },
        result_extra={
            "diagnostic_cell": create_minimal_omwgame.DIAGNOSTIC_CELL_NAME,
            "diagnostic_cell_kind": "empty interior",
            "start_cell_configured": True,
            "skip_menu": True,
            "new_game_sequence": False,
            "skeleton": "USRDIR/smoke/meshes/base_anim.nif",
            "first_person_skeleton": (
                "USRDIR/smoke/meshes/xbase_anim.1st.nif"
            ),
            "skeleton_bytes": EXPECTED_SKELETON_BYTES,
            "skeleton_sha256": EXPECTED_SKELETON_SHA256,
            "skeleton_geometry": False,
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
