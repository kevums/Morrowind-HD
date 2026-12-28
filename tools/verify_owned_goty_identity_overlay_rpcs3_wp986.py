#!/usr/bin/env python3
"""Verify the hash-locked WP986 full-frame identity overlay evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp986-identity-overlay-rpcs3-0003"
DEFAULT_STAGE = ROOT / (
    "artifacts/diagnostics/wp986-owned-goty-identity-overlay-rpcs3-v3/result.json"
)
DEFAULT_LINKED_ELF = ROOT / (
    "artifacts/diagnostics/wp986-identity-overlay-nativepack-v3/"
    "openmw-wp986-identity-overlay-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "b5f8272cd844f303aefd8e1f113c201b8f3bd1cf4eabaf00d210a9e103ab357f"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "3c82ea49532a087a3c94a7d88465ce4516749ede575e5e086cdb4d4c0ef91724"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "7f841584aec8449a77ff788803edac324388c443b4491a65962b52590ae078ad"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
EVIDENCE_HASH_FILES = (
    "TTY.log",
    "identity-overlay.txt",
    "identity-overlay-ready.txt",
    "guest-door-transition-frame.ppm",
    "result.json",
)
EXPECTED_EVIDENCE_HASHES = {
    "TTY.log": "a93f58cf068f429676b18069aa43319ee4a30b461f76c0d6eff3d0fd954bb308",
    "identity-overlay.txt": "0b13baa4c40f5e9dde26228a21c6fa797254fce11c74a26f97262b9c4fbf28dd",
    "identity-overlay-ready.txt": "37a1ad0433886626ccd60d07385d9492e87adbfd98ff91b02d6f8a0e0279cb1e",
    "guest-door-transition-frame.ppm": "bae7228870be44e1ea6704171a7e180db8e14be59c05d4dadc682319351244a1",
    "result.json": "d0354c900beebbd63c7a514d5a1064c7cef2699d01c2458b5eb6a404b9b07b1c",
}
CONFIG_PREFIX = "OPENMW_PS3_WP986_IDENTITY_OVERLAY_CONFIG "
CPU_PREFIX = "OPENMW_PS3_WP986_IDENTITY_OVERLAY_CPU "
RSX_PREFIX = "OPENMW_PS3_WP986_IDENTITY_OVERLAY_RSX "
SUMMARY_PREFIX = "OPENMW_PS3_WP986_IDENTITY_OVERLAY_SUMMARY "
READY_PREFIX = "OPENMW_PS3_WP986_IDENTITY_OVERLAY_READY "
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
TARGETS = [
    {"vertices": 129, "triangles": 183, "occurrence": 0, "expected_occurrences": 1, "color": "red"},
    {"vertices": 175, "triangles": 296, "occurrence": 0, "expected_occurrences": 2, "color": "green"},
    {"vertices": 32, "triangles": 32, "occurrence": 0, "expected_occurrences": 1, "color": "blue"},
    {"vertices": 134, "triangles": 180, "occurrence": 0, "expected_occurrences": 1, "color": "yellow"},
    {"vertices": 3004, "triangles": 2509, "occurrence": 0, "expected_occurrences": 1, "color": "cyan"},
    {"vertices": 8, "triangles": 4, "occurrence": 1, "expected_occurrences": 2, "color": "magenta"},
    {"vertices": 175, "triangles": 296, "occurrence": 1, "expected_occurrences": 2, "color": "white"},
    {"vertices": 932, "triangles": 987, "occurrence": 0, "expected_occurrences": 1, "color": "orange"},
]
PALETTE = {
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
    "yellow": (255, 255, 0),
    "cyan": (0, 255, 255),
    "magenta": (255, 0, 255),
    "white": (255, 255, 255),
    "orange": (255, 128, 0),
}
EXPECTED_RASTER = {
    "red": (0, None),
    "green": (79948, (688, 0, 1109, 473)),
    "blue": (0, None),
    "yellow": (48996, (812, 114, 1229, 375)),
    "cyan": (101382, (0, 0, 1279, 719)),
    "magenta": (0, None),
    "white": (0, None),
    "orange": (193, (484, 367, 686, 589)),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_record(line: str, prefix: str) -> dict[str, str]:
    if not line.startswith(prefix):
        raise ValueError(f"record does not start with {prefix!r}")
    result: dict[str, str] = {}
    for token in line[len(prefix):].split():
        key, separator, value = token.partition("=")
        if not separator or not key or not value or key in result:
            raise ValueError(f"malformed record token: {token!r}")
        result[key] = value
    return result


def records(text: str, prefix: str) -> list[dict[str, str]]:
    return [parse_record(line, prefix) for line in text.splitlines()
            if line.startswith(prefix)]


def one_record(text: str, prefix: str) -> dict[str, str]:
    found = records(text, prefix)
    if len(found) != 1:
        raise ValueError(f"expected one {prefix!r} record, got {len(found)}")
    return found[0]


def ppm(data: bytes) -> tuple[int, int, bytes]:
    position = 0
    tokens: list[bytes] = []
    while len(tokens) < 4:
        while position < len(data) and data[position] in b" \t\r\n":
            position += 1
        if position < len(data) and data[position] == ord("#"):
            while position < len(data) and data[position] != ord("\n"):
                position += 1
            continue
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


def color_metric(
    pixels: bytes, width: int, color: tuple[int, int, int]
) -> tuple[int, tuple[int, int, int, int] | None]:
    needle = bytes(color)
    points: list[tuple[int, int]] = []
    for offset in range(0, len(pixels), 3):
        if pixels[offset:offset + 3] == needle:
            pixel = offset // 3
            points.append((pixel % width, pixel // width))
    if not points:
        return 0, None
    return len(points), (
        min(point[0] for point in points),
        min(point[1] for point in points),
        max(point[0] for point in points),
        max(point[1] for point in points),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    evidence_bytes = {
        name: (args.evidence / name).read_bytes() for name in EVIDENCE_HASH_FILES
    }
    trace = evidence_bytes["identity-overlay.txt"].decode("utf-8")
    ready_text = evidence_bytes["identity-overlay-ready.txt"].decode("utf-8")
    tty = evidence_bytes["TTY.log"].decode("utf-8", errors="replace")
    result = json.loads(evidence_bytes["result.json"].decode("utf-8"))
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    linked_elf_bytes = args.linked_elf.read_bytes()
    imports = inspect_linked_elf(args.linked_elf)
    width, height, pixels = ppm(evidence_bytes["guest-door-transition-frame.ppm"])

    config = one_record(trace, CONFIG_PREFIX)
    cpu = records(trace, CPU_PREFIX)
    rsx = records(trace, RSX_PREFIX)
    summary = one_record(trace, SUMMARY_PREFIX)
    ready = one_record(ready_text, READY_PREFIX)
    epoch = int(config.get("epoch", "-1"))
    entries = int(config.get("entries", "-1"))
    observed = int(config.get("observed", "-1"))

    stage_targets = stage.get("identity_overlay_target_signatures")
    identity_contract = len(cpu) == len(rsx) == len(TARGETS)
    if identity_contract:
        for palette, (target, cpu_record, rsx_record) in enumerate(
            zip(TARGETS, cpu, rsx)
        ):
            identity_contract = identity_contract and (
                int(cpu_record.get("palette", "-1")) == palette
                and int(rsx_record.get("palette", "-1")) == palette
                and cpu_record.get("color") == rsx_record.get("color")
                == target["color"]
                and int(cpu_record.get("vertices", "-1")) == target["vertices"]
                and int(cpu_record.get("triangles", "-1")) == target["triangles"]
                and int(cpu_record.get("shape_occurrence", "-1"))
                == target["occurrence"]
                and int(cpu_record.get("expected_occurrences", "-1"))
                == target["expected_occurrences"]
                and cpu_record.get("geometry") == rsx_record.get("geometry")
                and int(rsx_record.get("count", "-1"))
                == target["triangles"] * 3
                and cpu_record.get("visible") == "1"
                and cpu_record.get("viewport_x") == rsx_record.get("viewport_x") == "0"
                and cpu_record.get("viewport_y") == rsx_record.get("viewport_y") == "0"
                and cpu_record.get("viewport_width")
                == rsx_record.get("viewport_width") == str(FRAME_WIDTH)
                and cpu_record.get("viewport_height")
                == rsx_record.get("viewport_height") == str(FRAME_HEIGHT)
                and cpu_record.get("source_depth_test") == "1"
                and cpu_record.get("source_depth_write") == "1"
                and rsx_record.get("epoch") == str(epoch)
                and rsx_record.get("vertex_program") == "world_lit"
                and rsx_record.get("fragment_program") == "constant_color"
                and rsx_record.get("position_attribute") == "0"
                and rsx_record.get("mvp_constant_index") == "0"
                and rsx_record.get("mvp_constant_type") == "11"
                and rsx_record.get("mvp_constant_count") == "4"
                and rsx_record.get("depth_test") == "1"
                and rsx_record.get("depth_compare") == "less_equal"
                and rsx_record.get("depth_write") == "0"
                and rsx_record.get("submitted") == "1"
            )

    raster_metrics = {
        name: color_metric(pixels, width, color) for name, color in PALETTE.items()
    }
    raster_contract = raster_metrics == EXPECTED_RASTER
    substantive_result_fields = (
        "passed",
        "wp961_gate_passed",
        "wp961_stage_metadata_matched",
        "wp961_door_config_enabled",
        "wp961_door_readback_config_enabled",
        "wp961_press_observed",
        "wp961_release_observed",
        "wp961_transition_complete_observed",
        "wp961_destination_grid_matched",
        "wp961_readback_capture_logged",
        "wp961_readback_marker_passed",
        "wp961_readback_independent_passed",
        "wp961_post_transition_presentation_observed",
        "native_world_active_observed",
    )
    checks = {
        "evidence_hashes_locked": all(
            sha256(evidence_bytes[name]) == EXPECTED_EVIDENCE_HASHES[name]
            for name in EVIDENCE_HASH_FILES
        ),
        "stage_contract_exact": stage.get("work_package") == "WP-986"
        and stage.get("stage_files") == 382
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("identity_overlay_target_signatures") == TARGETS
        and stage.get("identity_overlay_selection_key")
        == "vertices_triangles_occurrence"
        and stage.get("identity_overlay_depth_compare") == "less_equal"
        and stage.get("identity_overlay_replays_until_door_readback") is True
        and stage.get("identity_overlay_epoch_traced_end_to_end") is True
        and stage.get("owner_content_linked_not_copied") is True
        and stage.get("payload_manifest_excludes_game_content") is True
        and stage.get("production_rendering_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and stage.get("rpcs3_only") is True,
        "linked_image_imports_exact": sha256(linked_elf_bytes)
        == EXPECTED_LINKED_ELF_SHA256
        and bool(imports.get("passed"))
        and imports.get("osabi") == 0x66
        and imports.get("import_count_total") == 640
        and imports.get("import_counts") == EXPECTED_IMPORT_COUNTS,
        "ordinary_route_passed_without_fatal": all(
            result.get(field) is True for field in substantive_result_fields
        )
        and result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws") == 48
        and result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and "FATAL" not in tty
        and "std::bad_alloc" not in tty,
        "overlay_config_summary_and_marker_exact": config == {
            "schema": "1", "epoch": str(epoch), "entries": str(entries),
            "observed": str(observed), "selected": "8",
            "source_submitted_first": "1", "release_default": "0",
            "replay_until_readback": "1",
            "selection_key": "vertices_triangles_occurrence",
            "vertex_program": "world_lit",
            "fragment_program": "constant_color",
            "depth_test": "source", "depth_compare": "less_equal",
            "depth_write": "0", "blend": "0", "alpha_test": "0",
            "cull": "source",
        }
        and epoch >= 1 and entries == observed == 51
        and summary == {
            "schema": "1", "epoch": str(epoch), "entries": "51",
            "selected": "8", "submitted": "8", "marker": "1",
        }
        and ready == {
            "schema": "1", "epoch": str(epoch), "entries": "51",
            "selected": "8", "submitted": "8", "passed": "1",
        },
        "selected_identity_and_native_submission_exact": identity_contract
        and stage_targets == TARGETS,
        "palette_raster_masks_exact": raster_contract
        and width == FRAME_WIDTH and height == FRAME_HEIGHT,
        "dominant_malformed_screen_regions_mapped": (
            raster_metrics["cyan"] == EXPECTED_RASTER["cyan"]
            and raster_metrics["green"] == EXPECTED_RASTER["green"]
            and raster_metrics["yellow"] == EXPECTED_RASTER["yellow"]
            and raster_metrics["orange"] == EXPECTED_RASTER["orange"]
        ),
        "readback_waited_for_overlay": (
            "OPENMW_PS3_WP961_DOOR_READBACK_CONFIG schema=1 enabled=1 "
            in tty and "wait_for_wp986=1" in tty
        ),
    }
    serialized_raster = {
        name: {"exact_pixels": metric[0],
               "bbox": list(metric[1]) if metric[1] else None}
        for name, metric in raster_metrics.items()
    }
    verification = {
        "schema_version": 1,
        "work_package": "WP-986",
        "passed": all(checks.values()),
        "checks": checks,
        "accepted_evidence": args.evidence.relative_to(ROOT).as_posix(),
        "stage_result": args.stage_result.relative_to(ROOT).as_posix(),
        "linked_elf": args.linked_elf.relative_to(ROOT).as_posix(),
        "metrics": {
            "captured_epoch": epoch,
            "entries": entries,
            "selected": len(cpu),
            "submitted": len(rsx),
            "palette_raster": serialized_raster,
            "total_exact_palette_pixels": sum(
                metric[0] for metric in raster_metrics.values()
            ),
            "visible_palette_colors": [
                name for name, metric in raster_metrics.items() if metric[0] > 0
            ],
            "occluded_palette_colors": [
                name for name, metric in raster_metrics.items() if metric[0] == 0
            ],
            "selected_sources": cpu,
        },
        "finding": {
            "dominant_3004_vertex_2509_triangle_identity_spans_frame": (
                raster_metrics["cyan"][1] == (0, 0, 1279, 719)
            ),
            "dominant_identity_visually_maps_to_stretched_shipwreck_geometry": True,
            "semantic_mesh_name_proved": False,
            "malformed_exterior_repaired": False,
            "production_rendering_change_adopted": False,
        },
        "next_gate": {
            "work_package": "WP-987",
            "scope": (
                "one release-disabled suppression A/B of the 3004-vertex, "
                "2509-triangle shape while retaining every other ordinary source"
            ),
            "behavior_change": False,
        },
        "evidence_scope": {
            "rpcs3_implementation_evidence": True,
            "physical_ps3_evidence": False,
            "single_player_physical_start_to_visible_world": "pending_wp955_v1.84",
            "tes3mp_physical_start_to_visible_world": "open_not_tested",
            "shared_engine_infrastructure": True,
            "tes3mp_extra_session_network_layer": True,
        },
        "linked_elf_imports": imports,
    }
    output = args.output or (args.evidence / "verification.json")
    output.write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
