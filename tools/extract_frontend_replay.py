#!/usr/bin/env python3
"""Extract asset-free, representative WP-125 front-end replay frames."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from inspect_openmw_trace import (
    CALL_RE,
    FIXED_FUNCTION_PREFIXES,
    STATE_PREFIXES,
    decode_shader_source,
    enum_value,
    is_draw,
    named_integer,
    named_value,
    parse_integer,
    sha256_file,
    sha256_text,
)


FNV_OFFSET = 14695981039346656037
FNV_PRIME = 1099511628211
SWAP_FUNCTIONS = {"wglSwapBuffers", "SwapBuffers", "glXSwapBuffers", "eglSwapBuffers"}
MATERIAL_PREFIXES = (
    "glBlend",
    "glColorMask",
    "glCull",
    "glDepth",
    "glFog",
    "glFrontFace",
    "glLight",
    "glMaterial",
    "glPolygon",
    "glScissor",
    "glStencil",
    "glUniform",
    "glViewport",
)
GEOMETRY_FUNCTIONS = {
    "glClientActiveTexture",
    "glColorPointer",
    "glDisableClientState",
    "glDisableVertexAttribArray",
    "glEnableClientState",
    "glEnableVertexAttribArray",
    "glNormalPointer",
    "glTexCoordPointer",
    "glVertexAttribPointer",
    "glVertexPointer",
}

OPCODES = {
    "set_pass": 1,
    "set_program": 2,
    "bind_array_buffer": 3,
    "bind_element_buffer": 4,
    "bind_texture": 5,
    "set_material_state": 6,
    "set_geometry_state": 7,
    "draw": 8,
}


def fnv64_bytes(value: bytes, seed: int = FNV_OFFSET) -> int:
    result = seed
    for byte in value:
        result ^= byte
        result = (result * FNV_PRIME) & 0xFFFFFFFFFFFFFFFF
    return result


def fnv64_text(value: str) -> int:
    return fnv64_bytes(value.encode("utf-8"))


def mix_u64(seed: int, value: int) -> int:
    return fnv64_bytes(value.to_bytes(8, "little"), seed)


def mix_values(values: list[int]) -> int:
    result = FNV_OFFSET
    for value in values:
        result = mix_u64(result, value)
    return result


def stable_argument_value(function: str, arguments: str) -> int:
    # The selected raw trace is itself hash-locked. Hashing the normalized dump
    # arguments retains exact uniform/state differences without storing assets.
    return fnv64_text(f"{function}({arguments})")


def state_slot(function: str, arguments: str) -> int:
    if function in ("glEnable", "glDisable"):
        return fnv64_text(f"cap:{enum_value(arguments, 'cap') or arguments}")
    if function.startswith("glUniform"):
        return fnv64_text(
            f"uniform:{function}:{named_integer(arguments, 'location') or 0}"
        )
    target = enum_value(arguments, "target")
    return fnv64_text(f"{function}:{target or ''}")


def resource_label(kind: str, raw: int) -> int:
    return 0 if raw == 0 else fnv64_text(f"{kind}:{raw}")


def texture_slot(active_texture: str) -> int:
    match = re.search(r"GL_TEXTURE(\d+)", active_texture)
    return int(match.group(1)) if match else 0


def draw_count(function: str, arguments: str) -> int:
    count = named_integer(arguments, "count")
    if count is not None:
        return max(0, count)
    if function.startswith("glDrawArrays"):
        return max(0, named_integer(arguments, "count") or 0)
    return 0


@dataclass
class ShaderTracker:
    shader_stage: dict[int, str] = field(default_factory=dict)
    shader_source: dict[int, str] = field(default_factory=dict)
    program_shaders: dict[int, set[int]] = field(
        default_factory=lambda: collections.defaultdict(set)
    )
    program_permutations: dict[int, str] = field(default_factory=dict)

    def process(self, function: str, arguments: str, result: str | None) -> None:
        if function == "glCreateShader":
            shader = parse_integer(result)
            if shader is not None:
                self.shader_stage[shader] = enum_value(arguments, "type") or "unknown"
        elif function == "glShaderSource":
            shader = named_integer(arguments, "shader")
            source = decode_shader_source(arguments)
            if shader is not None and source is not None:
                self.shader_source[shader] = sha256_text(source)
        elif function == "glAttachShader":
            program = named_integer(arguments, "program")
            shader = named_integer(arguments, "shader")
            if program is not None and shader is not None:
                self.program_shaders[program].add(shader)
        elif function == "glDetachShader":
            program = named_integer(arguments, "program")
            shader = named_integer(arguments, "shader")
            if program is not None and shader is not None:
                self.program_shaders[program].discard(shader)
        elif function == "glLinkProgram":
            program = named_integer(arguments, "program")
            if program is not None:
                attached = [
                    {
                        "stage": self.shader_stage.get(shader, "unknown"),
                        "sha256": self.shader_source[shader],
                    }
                    for shader in sorted(self.program_shaders[program])
                    if shader in self.shader_source
                ]
                self.program_permutations[program] = sha256_text(
                    json.dumps(attached, sort_keys=True, separators=(",", ":"))
                )


@dataclass
class SelectedFrame:
    frame_index: int
    draw_distance: int
    events: list[dict[str, int]]
    records: list[dict[str, int | str]]
    functions: dict[str, int]


class ReplayExtractor:
    def __init__(self, scene: str, target_draws: int, mapped_permutations: set[str]) -> None:
        self.scene = scene
        self.target_draws = target_draws
        self.mapped_permutations = mapped_permutations
        self.shaders = ShaderTracker()
        self.frame_index = 0
        self.best: SelectedFrame | None = None
        self.current_program = 0
        self.current_program_key = 0
        self.current_program_permutation = "unlinked-or-fixed-function"
        self.current_pass_key = resource_label("framebuffer", 0)
        self.active_texture = "GL_TEXTURE0"
        self.array_buffer = 0
        self.element_buffer = 0
        self.textures: dict[int, int] = {}
        self.material_states: dict[int, int] = {}
        self.geometry_states: dict[int, int] = {}
        self.events: list[dict[str, int]] = []
        self.records: list[dict[str, int | str]] = []
        self.functions: collections.Counter[str] = collections.Counter()

    @staticmethod
    def _event(opcode: str, *, slot: int = 0, count: int = 0, mode: int = 0,
               key: int = 0, value: int = 0, indexed: bool = False) -> dict[str, int]:
        return {
            "opcode": OPCODES[opcode],
            "slot": slot,
            "indexed": int(indexed),
            "count": count,
            "mode": mode,
            "key": key,
            "value": value,
        }

    def _snapshot_events(self) -> list[dict[str, int]]:
        events = [
            self._event("set_pass", key=self.current_pass_key),
            self._event("set_program", key=self.current_program_key),
            self._event("bind_array_buffer", key=self.array_buffer),
            self._event("bind_element_buffer", key=self.element_buffer),
        ]
        events.extend(
            self._event("bind_texture", slot=slot, key=value)
            for slot, value in sorted(self.textures.items())
        )
        events.extend(
            self._event("set_material_state", key=key, value=value)
            for key, value in sorted(self.material_states.items())
        )
        events.extend(
            self._event("set_geometry_state", key=key, value=value)
            for key, value in sorted(self.geometry_states.items())
        )
        return events

    def _material_key(self) -> int:
        values = [self.current_program_key]
        for slot, value in sorted(self.textures.items()):
            values.extend((slot, value))
        for key, value in sorted(self.material_states.items()):
            values.extend((key, value))
        return mix_values(values)

    def _mesh_key(self) -> int:
        values = [self.array_buffer, self.element_buffer]
        for key, value in sorted(self.geometry_states.items()):
            values.extend((key, value))
        return mix_values(values)

    def _finish_frame(self) -> None:
        draws = len(self.records)
        if draws:
            distance = abs(draws - self.target_draws)
            if self.best is None or distance < self.best.draw_distance:
                self.best = SelectedFrame(
                    frame_index=self.frame_index,
                    draw_distance=distance,
                    events=list(self.events),
                    records=list(self.records),
                    functions=dict(sorted(self.functions.items())),
                )
        self.frame_index += 1
        self.events = self._snapshot_events()
        self.records = []
        self.functions.clear()

    def _set_material(self, function: str, arguments: str, value: int | None = None) -> None:
        key = state_slot(function, arguments)
        if value is None:
            value = stable_argument_value(function, arguments)
        self.material_states[key] = value
        self.events.append(self._event("set_material_state", key=key, value=value))

    def _set_geometry(self, function: str, arguments: str) -> None:
        key = state_slot(function, arguments)
        value = stable_argument_value(function, arguments)
        self.geometry_states[key] = value
        self.events.append(self._event("set_geometry_state", key=key, value=value))

    def process(self, line: str) -> None:
        match = CALL_RE.match(line.rstrip("\r\n"))
        if not match:
            return
        function = match.group("function")
        arguments = match.group("arguments")
        result = match.group("result")
        self.shaders.process(function, arguments, result)

        if function in SWAP_FUNCTIONS:
            self._finish_frame()
            return

        handled = False
        if function == "glUseProgram":
            self.current_program = named_integer(arguments, "program") or 0
            self.current_program_permutation = self.shaders.program_permutations.get(
                self.current_program, "unlinked-or-fixed-function"
            )
            self.current_program_key = fnv64_text(self.current_program_permutation)
            self.events.append(self._event("set_program", key=self.current_program_key))
            handled = True
        elif function == "glBindFramebuffer":
            target = enum_value(arguments, "target") or "GL_FRAMEBUFFER"
            if target in ("GL_FRAMEBUFFER", "GL_DRAW_FRAMEBUFFER"):
                raw = named_integer(arguments, "framebuffer") or 0
                self.current_pass_key = resource_label("framebuffer", raw)
                self.events.append(self._event("set_pass", key=self.current_pass_key))
                handled = True
        elif function == "glActiveTexture":
            self.active_texture = enum_value(arguments, "texture") or "GL_TEXTURE0"
            handled = True
        elif function == "glBindTexture":
            slot = texture_slot(self.active_texture)
            raw = named_integer(arguments, "texture") or 0
            value = resource_label("texture", raw)
            self.textures[slot] = value
            self.events.append(self._event("bind_texture", slot=slot, key=value))
            handled = True
        elif function == "glBindBuffer":
            target = enum_value(arguments, "target") or ""
            raw = named_integer(arguments, "buffer") or 0
            value = resource_label("buffer", raw)
            if target == "GL_ARRAY_BUFFER":
                self.array_buffer = value
                self.events.append(self._event("bind_array_buffer", key=value))
                handled = True
            elif target == "GL_ELEMENT_ARRAY_BUFFER":
                self.element_buffer = value
                self.events.append(self._event("bind_element_buffer", key=value))
                handled = True
        elif function in ("glEnable", "glDisable"):
            self._set_material(function, arguments, 1 if function == "glEnable" else 0)
            handled = True
        elif function.startswith(MATERIAL_PREFIXES) or function.startswith(FIXED_FUNCTION_PREFIXES):
            self._set_material(function, arguments)
            handled = True
        elif function in GEOMETRY_FUNCTIONS:
            self._set_geometry(function, arguments)
            handled = True

        if is_draw(function):
            count = draw_count(function, arguments)
            mode_name = enum_value(arguments, "mode") or "unspecified"
            mode = fnv64_text(mode_name) & 0xFFFFFFFF
            indexed = "Elements" in function
            self.events.append(
                self._event("draw", count=count, mode=mode, indexed=indexed)
            )
            self.records.append(
                {
                    "pass_key": self.current_pass_key,
                    "program_key": self.current_program_key,
                    "material_key": self._material_key(),
                    "mesh_key": self._mesh_key(),
                    "mode": mode,
                    "count": count,
                    "indexed": int(indexed),
                    "program_permutation": self.current_program_permutation,
                    "shader_mapped": int(
                        self.current_program_permutation in self.mapped_permutations
                    ),
                }
            )
            handled = True

        if handled:
            self.functions[function] += 1

    def result(self, trace: Path, dump_stderr: str) -> dict[str, object]:
        if self.records:
            self._finish_frame()
        if self.best is None:
            raise RuntimeError(f"no complete draw frame found in {trace}")
        records = self.best.records
        expected_hash = FNV_OFFSET
        for record in records:
            if int(record["count"]) == 0:
                continue
            for field in (
                "pass_key",
                "program_key",
                "material_key",
                "mesh_key",
                "mode",
                "count",
                "indexed",
            ):
                expected_hash = mix_u64(expected_hash, int(record[field]))
        permutations = collections.Counter(
            str(record["program_permutation"]) for record in records
        )
        compact_events = [
            [
                event["opcode"],
                event["slot"],
                event["indexed"],
                event["count"],
                event["mode"],
                event["key"],
                event["value"],
            ]
            for event in self.best.events
        ]
        compact_records = [
            [
                int(record["pass_key"]),
                int(record["program_key"]),
                int(record["material_key"]),
                int(record["mesh_key"]),
                int(record["mode"]),
                int(record["count"]),
                int(record["indexed"]),
            ]
            for record in records
        ]
        return {
            "scene": self.scene,
            "raw_trace": {
                "bytes": trace.stat().st_size,
                "sha256": sha256_file(trace),
                "tracked": False,
                "dump_warning": dump_stderr.strip(),
            },
            "target_draws_from_wp110": self.target_draws,
            "selected_frame_index": self.best.frame_index,
            "selected_draws": len(records),
            "submitted_draws": sum(int(record["count"]) != 0 for record in records),
            "no_op_draws": sum(int(record["count"]) == 0 for record in records),
            "target_distance": self.best.draw_distance,
            "compatibility_events": compact_events,
            "direct_records": compact_records,
            "expected_command_hash": f"0x{expected_hash:016x}",
            "observed_replay_functions": self.best.functions,
            "program_permutations": [
                {
                    "sha256": permutation,
                    "draws": count,
                    "shader_pack_mapped": permutation in self.mapped_permutations,
                }
                for permutation, count in sorted(permutations.items())
            ],
            "mapped_draws": sum(
                int(record["shader_mapped"])
                for record in records
                if int(record["count"]) != 0
            ),
        }


def extract(apitrace: Path, trace: Path, scene: str, target: int,
            mapped_permutations: set[str]) -> dict[str, object]:
    process = subprocess.Popen(
        [str(apitrace), "dump", "--color=never", "--multiline=false", str(trace)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    assert process.stdout is not None
    extractor = ReplayExtractor(scene, target, mapped_permutations)
    for line in process.stdout:
        extractor.process(line)
    assert process.stderr is not None
    stderr = process.stderr.read()
    if process.wait() != 0:
        raise RuntimeError(f"apitrace dump failed for {trace}: {stderr.strip()}")
    return extractor.result(trace, stderr)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        # Event and record arrays dominate this artifact. Keep it compact and
        # pair it with the human-readable WP-125 decision report.
        json.dump(value, stream, separators=(",", ":"))
        stream.write("\n")


def cpp_name(value: str) -> str:
    return "".join(part.capitalize() for part in value.split("_"))


def write_header(path: Path, value: dict[str, object]) -> None:
    lines = [
        "#pragma once",
        "",
        "#include \"FrontendReplayTypes.hpp\"",
        "",
        "#include <array>",
        "",
        "namespace OpenMWPS3::Renderer::Fixture",
        "{",
    ]
    fixtures: list[str] = []
    for scene_value in value["scenes"]:  # type: ignore[index]
        scene = scene_value  # type: ignore[assignment]
        name = cpp_name(str(scene["scene"]))
        events = scene["compatibility_events"]
        records = scene["direct_records"]
        lines.append(
            f"    inline constexpr std::array<CompatibilityEvent, {len(events)}> {name}Events = {{ {{"
        )
        for opcode, slot, indexed, count, mode, key, item_value in events:
            lines.append(
                "        { "
                f"static_cast<CompatibilityOpcode>({opcode}), {slot}, {str(indexed != 0).lower()}, "
                f"{count}U, {mode}U, 0x{key:016x}ULL, 0x{item_value:016x}ULL"
                " },"
            )
        lines.extend(("    } };", ""))
        lines.append(
            f"    inline constexpr std::array<DirectRecord, {len(records)}> {name}Records = {{ {{"
        )
        for pass_key, program_key, material_key, mesh_key, mode, count, indexed in records:
            lines.append(
                "        { "
                f"0x{pass_key:016x}ULL, 0x{program_key:016x}ULL, "
                f"0x{material_key:016x}ULL, 0x{mesh_key:016x}ULL, "
                f"{mode}U, {count}U, {str(indexed != 0).lower()}"
                " },"
            )
        lines.extend(("    } };", ""))
        fixtures.append(
            "        { "
            f'"{scene["scene"]}", {name}Events.data(), {name}Events.size(), '
            f"{name}Records.data(), {name}Records.size(), "
            f"{scene['expected_command_hash']}ULL, {scene['target_draws_from_wp110']}U, "
            f"{scene['selected_frame_index']}U, {scene['mapped_draws']}U, "
            f"{scene['submitted_draws']}U, {scene['no_op_draws']}U"
            " },"
        )
    lines.append(
        f"    inline constexpr std::array<WorkloadFixture, {len(fixtures)}> Workloads = {{ {{"
    )
    lines.extend(fixtures)
    lines.extend(("    } };", "}", ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apitrace", type=Path, required=True)
    parser.add_argument("--shader-pack", type=Path, required=True)
    parser.add_argument(
        "--scene",
        nargs=3,
        action="append",
        metavar=("NAME", "TARGET_DRAWS", "TRACE"),
        required=True,
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--header", type=Path)
    args = parser.parse_args()

    shader_pack = json.loads(args.shader_pack.read_text(encoding="utf-8"))
    mapped = {
        permutation
        for program in shader_pack["programs"]
        for permutation in program["openmw_permutations"]
    }
    scenes = [
        extract(args.apitrace, Path(trace), name, int(target), mapped)
        for name, target, trace in args.scene
    ]
    output = {
        "schema_version": 1,
        "work_package": "WP-125",
        "source_openmw_commit": "f4bec41444214a7903bebd178389ca22ca13f646",
        "source_wp110_report": "reports/renderer/wp110-desktop-trace.json",
        "selection": "complete frame with draw count nearest the locked WP-110 median",
        "event_model": {
            "opcodes": OPCODES,
            "compatibility_event_fields": [
                "opcode",
                "slot",
                "indexed",
                "count",
                "mode",
                "key",
                "value",
            ],
            "direct_record_fields": [
                "pass_key",
                "program_key",
                "material_key",
                "mesh_key",
                "mode",
                "count",
                "indexed",
            ],
            "hash": "64-bit FNV-1a over normalized semantic state and resolved draw fields",
            "asset_payloads": False,
        },
        "scenes": scenes,
    }
    write_json(args.output, output)
    if args.header is not None:
        write_header(args.header, output)
    print(
        json.dumps(
            {
                "status": "extracted",
                "output": str(args.output),
                "scenes": [
                    {
                        "name": scene["scene"],
                        "draws": scene["selected_draws"],
                        "events": len(scene["compatibility_events"]),
                        "hash": scene["expected_command_hash"],
                    }
                    for scene in scenes
                ],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
