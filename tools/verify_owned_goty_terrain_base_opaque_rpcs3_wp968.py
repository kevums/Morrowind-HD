#!/usr/bin/env python3
"""Verify the accepted WP968 opaque terrain-base RPCS3 evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp968-terrain-base-opaque-rpcs3-0004"
)
EXPECTED_EBOOT_SHA256 = (
    "0e98c593de1475b41aa8a960d7d41515bb776547fdd431a3d01cc11d1f350b4a"
)
EXPECTED_FRAME_SHA256 = (
    "8b0ffd6213279d68afe512970aea0b6cca94221e811777e20a07414f8f9954b4"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def marker_fields(tty: str, name: str) -> dict[str, str]:
    matches = re.findall(rf"(?m)^{re.escape(name)} schema=1 ([^\r\n]*)$", tty)
    if len(matches) != 1:
        return {}
    fields: dict[str, str] = {}
    for token in matches[0].split(" "):
        if "=" not in token:
            continue
        key, value = token.split("=", 1)
        fields[key] = value
    return fields


def exact_fields(actual: dict[str, str], expected: dict[str, str]) -> bool:
    return all(actual.get(key) == value for key, value in expected.items())


def verify(evidence: Path) -> dict[str, object]:
    tty_path = evidence / "TTY.log"
    base_result_path = evidence / "result.json"
    frame_result_path = evidence / "door-transition-frame-verification.json"
    frame_path = evidence / "guest-door-transition-frame.ppm"
    required = (tty_path, base_result_path, frame_result_path, frame_path)
    missing = [path.name for path in required if not path.is_file()]
    if missing:
        return {
            "schema_version": 1,
            "work_package": "WP-968",
            "passed": False,
            "missing_files": missing,
            "physical_ps3_evidence": False,
        }

    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    base = json.loads(base_result_path.read_text(encoding="utf-8-sig"))
    frame = json.loads(frame_result_path.read_text(encoding="utf-8-sig"))
    config = marker_fields(
        tty, "OPENMW_PS3_WP968_TERRAIN_BASE_OPAQUE_CONFIG"
    )
    native = marker_fields(tty, "OPENMW_PS3_WP968_TERRAIN_BASE_NATIVE")
    census = marker_fields(tty, "OPENMW_PS3_WP968_TERRAIN_BASE_CENSUS")
    environment = marker_fields(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS")

    checks = {
        "base_runner_passed": base.get("passed") is True,
        "ordinary_door_gate_passed": base.get("wp961_gate_passed") is True,
        "single_player_session": base.get("expected_session_mode")
        == "SinglePlayer",
        "exact_eboot": base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("exact_eboot_matched") is True,
        "config_exact": exact_fields(
            config,
            {
                "enabled": "1",
                "base_blend": "0",
                "base_blendmap": "0",
                "blend_layers_unchanged": "1",
            },
        ),
        "native_program_exact": exact_fields(
            native,
            {
                "program": "terrain_base",
                "opaque": "1",
                "blendmap": "0",
                "shadows": "0",
                "radial_fog": "0",
                "exponential_fog": "0",
            },
        ),
        "terrain_census_exact": exact_fields(
            census,
            {
                "leaves": "16",
                "rejected": "0",
                "emitted": "16",
                "last_bridge": "0",
                "program_rejected": "0",
                "last_program": "0",
                "program_sha": "",
                "resource_visited": "16",
                "resource_submitted": "16",
                "last_resource": "0",
                "blend_leaves": "33",
                "blend_rejected": "33",
                "blend_submitted": "0",
            },
        ),
        "environment_census_matches": exact_fields(
            environment,
            {
                "terrain_base_leaves": "16",
                "terrain_base_rejected": "0",
                "terrain_base_emitted": "16",
                "terrain_base_resource_visited": "16",
                "terrain_base_submitted": "16",
                "terrain_base_last": "0",
                "terrain_blend_leaves": "33",
                "terrain_blend_rejected": "33",
                "terrain_blend_emitted": "0",
                "terrain_blend_resource_visited": "0",
                "terrain_blend_submitted": "0",
                "terrain_blend_last": "20",
            },
        ),
        "frame_independently_passed": frame.get("passed") is True
        and frame.get("valid") is True
        and (frame.get("width"), frame.get("height")) == (1280, 720),
        "frame_hash_exact": frame.get("sha256") == EXPECTED_FRAME_SHA256
        and sha256(frame_path) == EXPECTED_FRAME_SHA256,
        "post_transition_presented": base.get(
            "wp961_post_transition_presentation_observed"
        )
        is True
        and int(base.get("wp961_post_transition_frame_world_draws", 0)) >= 18,
        "no_fatal_or_allocation_diagnostic": re.search(
            r"(?i)(?:FATAL|std::bad_alloc|\bENOMEM\b)", tty
        )
        is None
        and int(base.get("fatal_lines", -1)) == 0
        and int(base.get("cell_enomem_lines", -1)) == 0,
        "rpcs3_not_physical": base.get("rpcs3_is_physical_ps3_evidence")
        is False,
    }
    return {
        "schema_version": 1,
        "work_package": "WP-968",
        "evidence": evidence.relative_to(ROOT).as_posix(),
        "checks": checks,
        "passed": all(checks.values()),
        "terrain_base": census,
        "terrain_environment": environment,
        "frame": {
            key: frame[key]
            for key in (
                "width",
                "height",
                "sha256",
                "first_rgb",
                "world_region_bright_pixels",
                "world_region_nonblack_pixels",
            )
        },
        "input_sha256": {
            "tty": sha256(tty_path),
            "base_result": sha256(base_result_path),
            "frame_result": sha256(frame_result_path),
            "frame": sha256(frame_path),
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    result = verify(evidence)
    output = args.output or evidence / "terrain-base-verification.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
