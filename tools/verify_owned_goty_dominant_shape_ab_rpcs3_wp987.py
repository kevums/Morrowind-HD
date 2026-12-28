#!/usr/bin/env python3
"""Verify the hash-locked WP987 same-binary dominant-shape A/B evidence."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTROL = ROOT / "reports/runtime/wp987-dominant-shape-control-rpcs3-0002"
DEFAULT_SUPPRESSED = ROOT / (
    "reports/runtime/wp987-dominant-shape-suppressed-rpcs3-0003"
)
DEFAULT_CONTROL_STAGE = ROOT / (
    "artifacts/diagnostics/"
    "wp987-owned-goty-dominant-shape-control-rpcs3-v3/result.json"
)
DEFAULT_SUPPRESSED_STAGE = ROOT / (
    "artifacts/diagnostics/"
    "wp987-owned-goty-dominant-shape-suppressed-rpcs3-v3/result.json"
)
DEFAULT_LINKED_ELF = ROOT / (
    "artifacts/diagnostics/wp987-dominant-shape-ab-nativepack-v3/"
    "openmw-wp987-dominant-shape-ab-linked.elf"
)
EBOOT_SHA256 = "e1bc25eaa1e731c871ce16acf4d15ac680f9f2cb40ae92ca992013443939ea23"
LINKED_ELF_SHA256 = "c29722b2d04e3481f8b2cabb0ebdb3009571cd34ca0c48a28c26c2a9c4dfb611"
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
FILES = (
    "TTY.log",
    "dominant-shape-suppression.txt",
    "dominant-shape-suppression-ready.txt",
    "guest-door-transition-frame.ppm",
    "result.json",
)
EXPECTED_HASHES = {
    "control": {
        "TTY.log": "acf1dd5184d09e6f8353cff165d187ac61637511dab57ab6251c28feac29aed3",
        "dominant-shape-suppression.txt": "0fac1675bb679488a5bdede1dabdbd79469a863f1ff2131a4110b0d0adf59eaf",
        "dominant-shape-suppression-ready.txt": "c50b44b3cc3f4114d91450ba1cbba512fad59ce4cc62073d754626f7c55f9e28",
        "guest-door-transition-frame.ppm": "6902a7d6c41e7db2a45b2eae81e781f84c1db410806d8cd3d76a7a79e5589cc6",
        "result.json": "cdf2c9b3c9af421667da314136b0ce55347870732a54a51867fac6b651b6ea61",
    },
    "suppressed": {
        "TTY.log": "3ca485d93061f4b52192b759407437c5f8b86cb6a8dee717c42fcad55c9257ef",
        "dominant-shape-suppression.txt": "b333a0bdcab257b7fb296cdfb9b1eb25179c788fee4d39e441746fed6c2c7bca",
        "dominant-shape-suppression-ready.txt": "c736638319ea24b67a2fb47a3bc5ba58699521605e1239835b312c0d1e75ab35",
        "guest-door-transition-frame.ppm": "dcd0bd0c04faac3dd37c6cca8c1066f3a938a63e390bdb5c051584ebad612d30",
        "result.json": "ac1dd8c8765f6f84ac2d81a54b012a4c4e2a2362d38af2d182dc2d4c960062fe",
    },
}
EXPECTED_PAYLOADS = {
    "control": "d574a047d521071e25537199856d9a3b1701fc32afd1198ab4180849586cfc6e",
    "suppressed": "bcf0562ac4bc527a59e0cf9e655b71c175c1a27accab7e1cc2bab6921c8d50e4",
}
CONFIG = "OPENMW_PS3_WP987_DOMINANT_SHAPE_SUPPRESSION_CONFIG "
TARGET = "OPENMW_PS3_WP987_DOMINANT_SHAPE_SUPPRESSION_TARGET "
SUMMARY = "OPENMW_PS3_WP987_DOMINANT_SHAPE_SUPPRESSION_SUMMARY "
READY = "OPENMW_PS3_WP987_DOMINANT_SHAPE_SUPPRESSION_READY "


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def record(text: str, prefix: str) -> dict[str, str]:
    lines = [line for line in text.splitlines() if line.startswith(prefix)]
    if len(lines) != 1:
        raise ValueError(f"expected one {prefix!r} record, got {len(lines)}")
    parsed: dict[str, str] = {}
    for token in lines[0][len(prefix):].split():
        key, separator, value = token.partition("=")
        if not separator or not key or not value or key in parsed:
            raise ValueError(f"malformed record token: {token!r}")
        parsed[key] = value
    return parsed


def ppm(data: bytes) -> tuple[int, int, bytes]:
    position = 0
    tokens: list[bytes] = []
    while len(tokens) < 4:
        while position < len(data) and data[position] in b" \t\r\n":
            position += 1
        end = position
        while end < len(data) and data[end] not in b" \t\r\n":
            end += 1
        tokens.append(data[position:end])
        position = end
    while position < len(data) and data[position] in b" \t\r\n":
        position += 1
    if tokens[0] != b"P6" or tokens[3] != b"255":
        raise ValueError("unsupported PPM")
    width, height = int(tokens[1]), int(tokens[2])
    pixels = data[position:]
    if len(pixels) != width * height * 3:
        raise ValueError("PPM payload size mismatch")
    return width, height, pixels


def pixels(data: bytes) -> list[tuple[int, int, int]]:
    return [tuple(data[offset:offset + 3]) for offset in range(0, len(data), 3)]


def bundle(root: Path) -> dict[str, object]:
    raw = {name: (root / name).read_bytes() for name in FILES}
    trace = raw["dominant-shape-suppression.txt"].decode("utf-8")
    ready_text = raw["dominant-shape-suppression-ready.txt"].decode("utf-8")
    width, height, image = ppm(raw["guest-door-transition-frame.ppm"])
    return {
        "raw": raw,
        "tty": raw["TTY.log"].decode("utf-8", errors="replace"),
        "result": json.loads(raw["result.json"].decode("utf-8")),
        "config": record(trace, CONFIG),
        "target": record(trace, TARGET),
        "summary": record(trace, SUMMARY),
        "ready": record(ready_text, READY),
        "width": width,
        "height": height,
        "image": image,
    }


def route_passed(item: dict[str, object]) -> bool:
    result = item["result"]
    assert isinstance(result, dict)
    required = (
        "passed", "wp961_gate_passed", "wp961_stage_metadata_matched",
        "wp961_action_sequence_ordered", "wp961_transition_complete_observed",
        "wp961_destination_grid_matched", "wp961_readback_marker_passed",
        "wp961_readback_independent_passed",
        "wp961_post_transition_presentation_observed",
        "native_world_active_observed",
    )
    return (
        all(result.get(field) is True for field in required)
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and re.search(
            r"(?m)^OPENMW_PS3_WP961_DOOR_READBACK_CONFIG schema=1 .*"
            r"wait_for_wp987=1\r?$", str(item["tty"])
        ) is not None
    )


def trace_passed(item: dict[str, object], variant: str) -> bool:
    config = item["config"]
    target = item["target"]
    summary = item["summary"]
    ready = item["ready"]
    assert all(isinstance(value, dict) for value in (config, target, summary, ready))
    expected = {
        "control": (49, 0, 1, 48, 49),
        "suppressed": (51, 1, 0, 50, 50),
    }[variant]
    observed, suppressed, target_submitted, non_target, ordinary = expected
    return (
        config.get("schema") == "2"
        and config.get("variant") == variant
        and config.get("release_default") == "0"
        and config.get("target_vertices") == "3004"
        and config.get("target_triangles") == "2509"
        and target.get("schema") == "2"
        and target.get("sequence") == "29"
        and target.get("traversal") == "51"
        and target.get("vertices") == "3004"
        and target.get("triangles") == "2509"
        and int(target.get("suppressed", "-1")) == suppressed
        and int(target.get("submitted", "-1")) == target_submitted
        and int(summary.get("observed", "-1")) == observed
        and summary.get("target_matches") == "1"
        and int(summary.get("suppressed", "-1")) == suppressed
        and int(summary.get("target_submitted", "-1")) == target_submitted
        and int(summary.get("non_target_submitted", "-1")) == non_target
        and int(summary.get("ordinary_submitted", "-1")) == ordinary
        and summary.get("passed") == summary.get("marker") == "1"
        and ready.get("schema") == "2"
        and ready.get("variant") == variant
        and ready.get("passed") == "1"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--suppressed", type=Path, default=DEFAULT_SUPPRESSED)
    parser.add_argument("--control-stage", type=Path, default=DEFAULT_CONTROL_STAGE)
    parser.add_argument(
        "--suppressed-stage", type=Path, default=DEFAULT_SUPPRESSED_STAGE
    )
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    runs = {
        "control": bundle(args.control),
        "suppressed": bundle(args.suppressed),
    }
    stages = {
        "control": json.loads(args.control_stage.read_text(encoding="utf-8")),
        "suppressed": json.loads(
            args.suppressed_stage.read_text(encoding="utf-8")
        ),
    }
    linked = args.linked_elf.read_bytes()
    imports = inspect_linked_elf(args.linked_elf)
    control_pixels = pixels(runs["control"]["image"])
    suppressed_pixels = pixels(runs["suppressed"]["image"])
    different = sum(a != b for a, b in zip(control_pixels, suppressed_pixels))
    control_common = Counter(control_pixels).most_common(2)
    suppressed_common = Counter(suppressed_pixels).most_common(2)

    def upper_left_dark(source: list[tuple[int, int, int]], threshold: int) -> int:
        return sum(
            max(source[y * 1280 + x]) < threshold
            for y in range(450) for x in range(700)
        )

    raster = {
        "different_pixels": different,
        "control_black_pixels": control_common[0][1],
        "control_clear_rgb": list(control_common[1][0]),
        "control_clear_pixels": control_common[1][1],
        "suppressed_black_pixels": suppressed_common[0][1],
        "suppressed_clear_rgb": list(suppressed_common[1][0]),
        "suppressed_clear_pixels": suppressed_common[1][1],
        "control_upper_left_dark_lt100": upper_left_dark(control_pixels, 100),
        "suppressed_upper_left_dark_lt100": upper_left_dark(
            suppressed_pixels, 100
        ),
        "control_upper_left_dark_lt45": upper_left_dark(control_pixels, 45),
        "suppressed_upper_left_dark_lt45": upper_left_dark(
            suppressed_pixels, 45
        ),
    }
    expected_raster = {
        "different_pixels": 605316,
        "control_black_pixels": 318121,
        "control_clear_rgb": [206, 227, 255],
        "control_clear_pixels": 288346,
        "suppressed_black_pixels": 339861,
        "suppressed_clear_rgb": [245, 235, 224],
        "suppressed_clear_pixels": 328665,
        "control_upper_left_dark_lt100": 55987,
        "suppressed_upper_left_dark_lt100": 15818,
        "control_upper_left_dark_lt45": 46948,
        "suppressed_upper_left_dark_lt45": 6728,
    }
    source_counts_mismatched = (
        runs["control"]["summary"]["observed"]
        != runs["suppressed"]["summary"]["observed"]
    )
    frame_draws_mismatched = (
        runs["control"]["result"]["wp961_post_transition_frame_world_draws"]
        != runs["suppressed"]["result"]["wp961_post_transition_frame_world_draws"]
    )
    checks = {
        "evidence_hashes_locked": all(
            sha256(runs[variant]["raw"][name]) == EXPECTED_HASHES[variant][name]
            for variant in runs for name in FILES
        ),
        "same_native_image_and_variant_stages": all(
            stages[variant].get("work_package") == "WP-987"
            and stages[variant].get("stage_files") == 382
            and stages[variant].get("eboot_sha256") == EBOOT_SHA256
            and stages[variant].get("linked_elf_sha256") == LINKED_ELF_SHA256
            and stages[variant].get("payload_manifest_sha256")
                == EXPECTED_PAYLOADS[variant]
            and stages[variant].get("dominant_shape_suppression_variant")
                == variant
            and stages[variant].get("owner_content_linked_not_copied") is True
            and stages[variant].get("physical_hardware_target") is False
            for variant in stages
        ),
        "linked_imports_exact": sha256(linked) == LINKED_ELF_SHA256
        and imports["passed"] is True
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS,
        "both_routes_passed": all(route_passed(item) for item in runs.values()),
        "control_trace_exact": trace_passed(runs["control"], "control"),
        "suppressed_trace_exact": trace_passed(
            runs["suppressed"], "suppressed"
        ),
        "same_target_shape_and_draw_slot": all(
            runs["control"]["target"][field]
                == runs["suppressed"]["target"][field]
            for field in ("sequence", "traversal", "vertices", "triangles")
        ),
        "raster_metrics_locked": raster == expected_raster,
        "strict_pixel_ab_rejected_for_timing_confound": (
            source_counts_mismatched and frame_draws_mismatched
            and raster["control_clear_rgb"] != raster["suppressed_clear_rgb"]
        ),
    }
    output = {
        "schema_version": 1,
        "work_package": "WP-987",
        "passed": all(checks.values()),
        "checks": checks,
        "raster": raster,
        "control_observed_sources": int(
            runs["control"]["summary"]["observed"]
        ),
        "suppressed_observed_sources": int(
            runs["suppressed"]["summary"]["observed"]
        ),
        "strict_pixel_ab_accepted": False,
        "bounded_inference": (
            "Together with the accepted WP986 cyan identity mask, the large "
            "upper-left dark-geometry reduction supports that shape "
            "(3004,2509) contributes the detached shipwreck-like rails/hull. "
            "The unmatched source counts and clear colors prohibit a strict "
            "pixel-for-pixel causal A/B claim."
        ),
        "physical_ps3_evidence": False,
    }
    rendered = json.dumps(output, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if output["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
