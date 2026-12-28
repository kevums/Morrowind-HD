#!/usr/bin/env python3
"""Verify the WP984 native WorldLit matrix-convention raster anchor."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp984-matrix-convention-anchor-rpcs3-0001"
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp984-owned-goty-matrix-convention-anchor-rpcs3-v1/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp984-matrix-convention-anchor-nativepack-v1/"
    "openmw-wp984-matrix-convention-anchor-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "bfcc2bf010a7c2cacd30551452dd3a0c740435053e3a7b2caf3078351eb6d5a9"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "dd8cfa07d66c5712c105178fbcca0c2efb60c34f949915aa424ef20f185f54d3"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "9e9ab7873d08f13f47b562c6855e6fc13f196571552895c08e699a8d8b3ed5bc"
)
EXPECTED_HASHES = {
    "tty": "ccaa81a90c5ec5913668289223c135385b7853c30b5cb4a227e3a3a02dc92602",
    "trace": "fcc64ce5a1694cee69a34077a974c866c92f0fd6f9d314dcb20aef0ae074cecd",
    "frame": "831592a6e978a0320e07f9b1203570c3d3d4be8b14435516fe457fe908199aab",
}
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
CPU_PREFIX = "OPENMW_PS3_WP984_CPU_MATRIX_ANCHOR "
RSX_PREFIX = "OPENMW_PS3_WP984_RSX_MATRIX_ANCHOR "
VERTICES = (
    (-0.25, -0.22, 0.0, 1.0),
    (0.25, -0.22, 0.0, 1.0),
    (0.0, 0.28, 0.0, 1.0),
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fields(line: str) -> dict[str, str]:
    return dict(re.findall(r"([a-zA-Z0-9_]+)=([^\s]+)", line))


def only_line(text: str, prefix: str) -> str:
    matches = [line for line in text.splitlines() if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one {prefix.strip()} record")
    return matches[0]


def named_line(text: str, name: str) -> str:
    matches = [line for line in text.splitlines() if line.startswith(name + "=")]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one {name} record")
    return matches[0].split("=", 1)[1]


def words(value: str) -> list[int]:
    result = [int(item, 16) for item in value.split(",")]
    if len(result) != 16:
        raise ValueError("matrix record must contain sixteen words")
    return result


def word_floats(value: str) -> list[float]:
    return [struct.unpack(">f", struct.pack(">I", word))[0] for word in words(value)]


def matrix(values: list[float]) -> list[list[float]]:
    return [values[offset : offset + 4] for offset in range(0, 16, 4)]


def multiply(left: list[list[float]], right: list[list[float]]) -> list[list[float]]:
    return [
        [sum(left[row][k] * right[k][column] for k in range(4)) for column in range(4)]
        for row in range(4)
    ]


def transpose(value: list[list[float]]) -> list[list[float]]:
    return [[value[column][row] for column in range(4)] for row in range(4)]


def transform(value: list[list[float]], vertex: tuple[float, ...]) -> list[float]:
    return [sum(value[row][column] * vertex[column] for column in range(4)) for row in range(4)]


def ndc_triangle(value: list[list[float]]) -> list[tuple[float, float]]:
    result = []
    for vertex in VERTICES:
        clip = transform(value, vertex)
        if abs(clip[3]) < 1.0e-7:
            raise ValueError("anchor candidate produced zero W")
        result.append((clip[0] / clip[3], clip[1] / clip[3]))
    return result


def ppm(data: bytes) -> tuple[int, int, bytes]:
    header_end = data.find(b"\n255\n")
    if header_end < 0:
        raise ValueError("unsupported PPM header")
    header = data[:header_end].splitlines()
    if len(header) != 2 or header[0] != b"P6":
        raise ValueError("unsupported PPM layout")
    width, height = map(int, header[1].split())
    pixels = data[header_end + len(b"\n255\n") :]
    if len(pixels) != width * height * 3:
        raise ValueError("PPM payload size mismatch")
    return width, height, pixels


def screen_triangle(
    triangle: list[tuple[float, float]], width: int, height: int
) -> list[tuple[float, float]]:
    return [
        ((x + 1.0) * width * 0.5, (1.0 - y) * height * 0.5)
        for x, y in triangle
    ]


def edge(
    first: tuple[float, float], second: tuple[float, float], point: tuple[float, float]
) -> float:
    return (point[0] - first[0]) * (second[1] - first[1]) - (
        point[1] - first[1]
    ) * (second[0] - first[0])


def coverage(
    triangle: list[tuple[float, float]], width: int, height: int, pixels: bytes
) -> dict[str, object]:
    min_x = max(0, math.floor(min(point[0] for point in triangle)))
    max_x = min(width - 1, math.ceil(max(point[0] for point in triangle)))
    min_y = max(0, math.floor(min(point[1] for point in triangle)))
    max_y = min(height - 1, math.ceil(max(point[1] for point in triangle)))
    signed_area = edge(triangle[0], triangle[1], triangle[2])
    inside = 0
    magenta = 0
    for y in range(min_y, max_y + 1):
        for x in range(min_x, max_x + 1):
            point = (x + 0.5, y + 0.5)
            edges = [
                edge(triangle[0], triangle[1], point),
                edge(triangle[1], triangle[2], point),
                edge(triangle[2], triangle[0], point),
            ]
            if (signed_area >= 0 and min(edges) >= 0) or (
                signed_area < 0 and max(edges) <= 0
            ):
                inside += 1
                offset = (y * width + x) * 3
                magenta += pixels[offset : offset + 3] == b"\xff\x00\xff"
    return {
        "triangle": [[round(x, 4), round(y, 4)] for x, y in triangle],
        "inside_pixels": inside,
        "magenta_pixels": magenta,
        "magenta_coverage": magenta / inside if inside else 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    trace_bytes = (args.evidence / "matrix-convention-anchor.txt").read_bytes()
    tty_bytes = (args.evidence / "TTY.log").read_bytes()
    frame_bytes = (args.evidence / "guest-door-transition-frame.ppm").read_bytes()
    trace = trace_bytes.decode("utf-8", errors="strict")
    tty = tty_bytes.decode("utf-8", errors="replace")
    result = json.loads((args.evidence / "result.json").read_text(encoding="utf-8"))
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    linked_elf_bytes = args.linked_elf.read_bytes()
    imports = inspect_linked_elf(args.linked_elf)

    cpu = fields(only_line(trace, CPU_PREFIX))
    rsx = fields(only_line(trace, RSX_PREFIX))
    projection_words = named_line(trace, "anchor_projection")
    model_view_words = named_line(trace, "anchor_model_view")
    mvp_words = named_line(trace, "anchor_mvp")
    upload_words = named_line(trace, "rsx_mvp_upload")
    projection = matrix(word_floats(projection_words))
    model_view = matrix(word_floats(model_view_words))
    traced_mvp = matrix(word_floats(mvp_words))

    products = {
        "projection_times_model_view": multiply(projection, model_view),
        "model_view_times_projection": multiply(model_view, projection),
    }
    products["transpose_projection_times_model_view"] = transpose(
        products["projection_times_model_view"]
    )
    products["transpose_model_view_times_projection"] = transpose(
        products["model_view_times_projection"]
    )

    width, height, pixels = ppm(frame_bytes)
    candidates = {
        name: coverage(screen_triangle(ndc_triangle(value), width, height), width, height, pixels)
        for name, value in products.items()
    }
    ranking = sorted(
        candidates,
        key=lambda name: float(candidates[name]["magenta_coverage"]),
        reverse=True,
    )
    magenta_points = [
        (offset // 3 % width, offset // 3 // width)
        for offset in range(0, len(pixels), 3)
        if pixels[offset : offset + 3] == b"\xff\x00\xff"
    ]

    expected_mvp = products["projection_times_model_view"]
    matrix_error = max(
        abs(expected_mvp[row][column] - traced_mvp[row][column])
        for row in range(4)
        for column in range(4)
    )
    exact_result_fields = (
        "passed",
        "wp961_gate_passed",
        "wp961_stage_metadata_matched",
        "wp961_door_config_enabled",
        "wp961_door_readback_config_enabled",
        "wp961_press_observed",
        "wp961_release_observed",
        "wp961_transition_complete_observed",
        "wp961_action_sequence_ordered",
        "wp961_ready_marker_observed",
        "wp961_readback_capture_logged",
        "wp961_readback_marker_passed",
        "wp961_readback_independent_passed",
        "wp961_post_transition_presentation_observed",
        "native_world_active_observed",
    )
    checks = {
        "evidence_hashes_locked": sha256(tty_bytes) == EXPECTED_HASHES["tty"]
        and sha256(trace_bytes) == EXPECTED_HASHES["trace"]
        and sha256(frame_bytes) == EXPECTED_HASHES["frame"],
        "stage_contract_exact": stage.get("work_package") == "WP-984"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256") == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("stage_files") == 382
        and stage.get("matrix_convention_anchor_enabled") is True
        and stage.get("matrix_convention_anchor_additive") is True
        and stage.get("matrix_convention_anchor_source_draw_submitted_first") is True
        and stage.get("matrix_convention_anchor_release_default") is False
        and stage.get("physical_hardware_target") is False
        and stage.get("rpcs3_only") is True,
        "linked_image_imports_exact": sha256(linked_elf_bytes)
        == EXPECTED_LINKED_ELF_SHA256
        and imports["osabi"] == 0x66
        and imports["import_count_total"] == 640
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS,
        "cpu_anchor_contract_exact": cpu.get("schema") == "1"
        and cpu.get("source_program") == "world_lit"
        and cpu.get("source_submitted") == "1"
        and cpu.get("additive") == "1"
        and cpu.get("release_default") == "0"
        and cpu.get("expected_order") == "projection_times_model_view"
        and cpu.get("shader_vector") == "column"
        and cpu.get("anchor_vertices") == "3",
        "native_reflection_and_submission_exact": rsx.get("schema") == "1"
        and rsx.get("vertex_program") == "world_lit"
        and rsx.get("fragment_program") == "constant_magenta"
        and rsx.get("position_attribute") == "0"
        and rsx.get("mvp_constant_index") == "0"
        and rsx.get("mvp_constant_type") == "11"
        and rsx.get("mvp_constant_count") == "4"
        and rsx.get("program_constant_start") == "0"
        and rsx.get("upload") == "four_raw_float4_rows"
        and rsx.get("shader_expression") == "mul_modelViewProjection_position"
        and rsx.get("depth_test") == "0"
        and rsx.get("depth_write") == "0"
        and rsx.get("cull") == "none"
        and rsx.get("submitted") == "1",
        "cpu_and_native_mvp_bit_identical": mvp_words == upload_words,
        "projection_times_model_view_matches_cpu_mvp": matrix_error < 1.0e-6,
        "raster_classifies_projection_times_model_view": ranking[0]
        == "projection_times_model_view"
        and float(candidates[ranking[0]]["magenta_coverage"]) > 0.98
        and float(candidates[ranking[1]]["magenta_coverage"]) < 0.01,
        "runner_route_passed_without_fatal": all(result.get(field) is True for field in exact_result_fields)
        and result.get("fatal_lines") == 0
        and result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and "FATAL" not in tty
        and "std::bad_alloc" not in tty,
    }
    output = {
        "schema_version": 1,
        "work_package": "WP-984",
        "evidence": args.evidence.as_posix(),
        "stage_result": args.stage_result.as_posix(),
        "linked_elf": args.linked_elf.as_posix(),
        "checks": checks,
        "metrics": {
            "width": width,
            "height": height,
            "exact_magenta_pixels": len(magenta_points),
            "magenta_bbox": {
                "min_x": min(point[0] for point in magenta_points),
                "max_x": max(point[0] for point in magenta_points),
                "min_y": min(point[1] for point in magenta_points),
                "max_y": max(point[1] for point in magenta_points),
            },
            "matrix_product_max_abs_error": matrix_error,
            "candidate_ranking": ranking,
            "candidate_coverage": candidates,
            "fatal_lines": result.get("fatal_lines"),
        },
        "conclusion": (
            "The native WorldLit raster matches projection_times_model_view. "
            "The ordinary OSG-to-Cg transpose/order chain is not the cause of the "
            "malformed post-door exterior seen in this RPCS3 run."
        ),
        "evidence_scope": {
            "rpcs3_implementation_evidence": True,
            "physical_ps3_evidence": False,
            "single_player_visible_world_hardware_gate": "open",
            "tes3mp_visible_world_hardware_gate": "open",
        },
    }
    output["passed"] = all(checks.values())
    rendered = json.dumps(output, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if output["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
