#!/usr/bin/env python3
"""Stage the owner-only WP-929 forced-fog production WorldLit fragment probe."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import stage_owned_goty_single_player_world_diagnostic_triangle_rpcs3_wp907 as wp907


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = wp907.DEFAULT_SOURCE_STAGE
DEFAULT_EBOOT = ROOT / (
    "artifacts/diagnostics/wp929-worldlit-forced-fog-fragment-runtime/EBOOT.BIN"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp929-owned-goty-single-player-worldlit-"
    "forced-fog-fragment-rpcs3"
)
DEFAULT_PROFILE = wp907.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = wp907.DEFAULT_REFERENCE_AUDIT
EBOOT_SHA256 = "405b25d3b86f00dc70ccbfa80de9d698da54f2e9b47e259e9541f12f6337cdb1"
FOG_SENTINEL_PATH = Path(
    "USRDIR/openmw/wp929-single-player-world-diagnostic-fog-fragment.enabled"
)
CONFIG_MARKER = "# WP-929 owner-only forced-fog WorldLit fragment RPCS3 A/B."
CONFIG_SUFFIX = wp907.CONFIG_SUFFIX.replace(wp907.CONFIG_MARKER, CONFIG_MARKER).replace(
    "OpenMW PS3 WP907", "OpenMW PS3 WP929"
)


def _rewrite_metadata(output_root: Path, result: dict[str, object]) -> None:
    shared = {
        "work_package": "WP-929",
        "purpose": (
            "owner-GOTY production WorldLit fragment forced-fog green "
            "known-triangle A/B"
        ),
        "source_work_package": "WP-929 forced-fog WorldLit fragment runtime",
        "runtime_worldlit_vertex_program": "world_lit_branch_free_primary",
        "runtime_worldlit_fragment_program": "world_lit",
        "wp907_known_triangle_control_reused": True,
        "wp929_forced_fog_fragment_sentinel": True,
        "forced_fog_color": [0.0, 1.0, 0.0, 1.0],
        "forced_fog_start": -1.0,
        "forced_fog_scale": 1.0,
        "known_triangle_view_z": 0.0,
        "expected_forced_fog_amount": 1.0,
        "expected_production_fragment_color": "green",
        "world_lit_fragment_shader_required": True,
        "ui_textured_fragment_required": False,
        "ordinary_world_lit_visibility_claimed": False,
        "physical_hardware_target": False,
    }
    result.update(shared)
    (output_root / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    verification_path = output_root / "STAGE-VERIFICATION.json"
    verification = json.loads(verification_path.read_text(encoding="utf-8"))
    verification.update(shared)
    verification_path.write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    previous_hash = wp907.EBOOT_SHA256
    previous_triangle = wp907.TRIANGLE_SENTINEL_PATH
    previous_marker = wp907.CONFIG_MARKER
    previous_suffix = wp907.CONFIG_SUFFIX
    wp907.EBOOT_SHA256 = EBOOT_SHA256
    wp907.TRIANGLE_SENTINEL_PATH = FOG_SENTINEL_PATH
    wp907.CONFIG_MARKER = CONFIG_MARKER
    wp907.CONFIG_SUFFIX = CONFIG_SUFFIX
    try:
        result = wp907.build_stage(
            source_stage,
            eboot,
            output_root,
            data_root,
            profile_path,
            reference_audit_path,
            force,
        )
    finally:
        wp907.EBOOT_SHA256 = previous_hash
        wp907.TRIANGLE_SENTINEL_PATH = previous_triangle
        wp907.CONFIG_MARKER = previous_marker
        wp907.CONFIG_SUFFIX = previous_suffix
    output_root = output_root.resolve(strict=True)
    _rewrite_metadata(output_root, result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT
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
