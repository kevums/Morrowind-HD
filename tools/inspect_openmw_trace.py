#!/usr/bin/env python3
"""Normalize apitrace captures into compact WP-110 renderer evidence."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import statistics
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


CALL_RE = re.compile(
    r"^(?P<number>\d+)(?:\s+@\d+)?\s+(?P<function>[A-Za-z_]\w*)\((?P<arguments>.*)\)"
    r"(?:\s+=\s+(?P<result>.*?))?(?:\s+//.*)?$"
)
INTEGER_RE = re.compile(r"(?<![A-Za-z0-9_])(?:0x[0-9a-fA-F]+|-?\d+)(?![A-Za-z0-9_])")
SHADER_STRING_RE = re.compile(r'\bstring\s*=\s*&(?P<value>"(?:\\.|[^"\\])*")')
DEFINE_RE = re.compile(
    r"^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)(?:[ \t]+([^\r\n]*?))?[ \t]*$",
    re.MULTILINE,
)
VERSION_RE = re.compile(r"^\s*#\s*version\s+([^\r\n]+)", re.MULTILINE)

DRAW_EXCLUSIONS = {"glDrawBuffer", "glDrawBuffers"}
STATE_PREFIXES = (
    "glEnable",
    "glDisable",
    "glBlend",
    "glDepth",
    "glStencil",
    "glCull",
    "glFrontFace",
    "glPolygon",
    "glScissor",
    "glViewport",
    "glColorMask",
    "glUseProgram",
    "glBind",
    "glActiveTexture",
)
BUFFER_UPLOADS = {"glBufferData", "glBufferSubData", "glBufferStorage"}
TEXTURE_UPLOAD_PREFIXES = (
    "glTexImage",
    "glTexSubImage",
    "glCompressedTexImage",
    "glCompressedTexSubImage",
    "glCopyTexImage",
    "glCopyTexSubImage",
)
FBO_PREFIXES = ("glBindFramebuffer", "glFramebuffer", "glBlitFramebuffer", "glDrawBuffer", "glReadBuffer")
QUERY_READBACK_PREFIXES = (
    "glBeginQuery",
    "glEndQuery",
    "glGetQuery",
    "glReadPixels",
    "glGetTexImage",
    "glGetBufferSubData",
    "glMapBuffer",
    "glUnmapBuffer",
    "glFenceSync",
    "glClientWaitSync",
    "glWaitSync",
    "glFinish",
)
FIXED_FUNCTION_PREFIXES = (
    "glBegin",
    "glEnd",
    "glVertex",
    "glNormal",
    "glTexCoord",
    "glMatrix",
    "glLoadMatrix",
    "glMultMatrix",
    "glPushMatrix",
    "glPopMatrix",
    "glMaterial",
    "glLight",
    "glFog",
    "glAlphaFunc",
    "glClipPlane",
)
UNSUPPORTED_PREFIXES = (
    "glDispatchCompute",
    "glPatchParameter",
    "glMultiDrawArraysIndirect",
    "glMultiDrawElementsIndirect",
    "glFramebufferTextureMultiview",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def write_text_lf(path: Path, value: str) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(value)


def parse_integer(value: str | None) -> int | None:
    if value is None:
        return None
    match = INTEGER_RE.search(value)
    if not match:
        return None
    return int(match.group(0), 0)


def named_value(arguments: str, name: str) -> str | None:
    match = re.search(rf"(?:^|,\s*){re.escape(name)}\s*=\s*([^,)]*)", arguments)
    return match.group(1).strip() if match else None


def named_integer(arguments: str, name: str) -> int | None:
    return parse_integer(named_value(arguments, name))


def enum_value(arguments: str, name: str) -> str | None:
    value = named_value(arguments, name)
    if value is None:
        return None
    match = re.search(r"GL_[A-Za-z0-9_]+", value)
    return match.group(0) if match else value


def generated_ids(arguments: str, name: str) -> list[int]:
    value = re.search(rf"\b{re.escape(name)}\s*=\s*&(.+)$", arguments)
    if not value:
        return []
    count = named_integer(arguments, "n")
    ids = [int(token, 0) for token in INTEGER_RE.findall(value.group(1))]
    return ids[:count] if count is not None else ids


def decode_shader_source(arguments: str) -> str | None:
    match = SHADER_STRING_RE.search(arguments)
    if not match:
        return None
    try:
        return json.loads(match.group("value"))
    except json.JSONDecodeError:
        return bytes(match.group("value")[1:-1], "utf-8").decode("unicode_escape", errors="replace")


def is_draw(function: str) -> bool:
    return (function.startswith("glDraw") and function not in DRAW_EXCLUSIONS) or function.startswith("glMultiDraw")


class Normalizer:
    def __init__(self) -> None:
        self._labels: dict[str, dict[int, str]] = collections.defaultdict(dict)

    def label(self, kind: str, raw: int | None) -> str:
        if raw in (None, 0):
            return "default" if kind == "framebuffer" else "none"
        labels = self._labels[kind]
        if raw not in labels:
            labels[raw] = f"{kind}-{len(labels) + 1}"
        return labels[raw]

    def counts(self) -> dict[str, int]:
        return {kind: len(values) for kind, values in sorted(self._labels.items())}


@dataclass
class PassRecord:
    draws: int = 0
    first_call: int | None = None
    last_call: int | None = None
    programs: set[str] = field(default_factory=set)
    textures: set[str] = field(default_factory=set)
    draw_functions: collections.Counter[str] = field(default_factory=collections.Counter)
    modes: collections.Counter[str] = field(default_factory=collections.Counter)


class TraceAnalyzer:
    def __init__(self, scene: str, trace: Path) -> None:
        self.scene = scene
        self.trace = trace
        self.functions: collections.Counter[str] = collections.Counter()
        self.category_counts: collections.Counter[str] = collections.Counter()
        self.normalizer = Normalizer()
        self.current_program = 0
        self.current_framebuffer = 0
        self.current_read_framebuffer = 0
        self.active_texture_unit = "GL_TEXTURE0"
        self.bound_buffers: dict[str, int] = {}
        self.bound_textures: dict[tuple[str, str], int] = {}
        self.framebuffer_attachments: dict[str, dict[str, str]] = collections.defaultdict(dict)
        self.shader_stage: dict[int, str] = {}
        self.shader_source: dict[int, dict[str, object]] = {}
        self.program_shaders: dict[int, set[int]] = collections.defaultdict(set)
        self.program_permutations: dict[int, str] = {}
        self.permutation_records: dict[str, list[dict[str, object]]] = {}
        self.shaders_by_hash: dict[str, dict[str, object]] = {}
        self.pass_records: dict[str, PassRecord] = collections.defaultdict(PassRecord)
        self.draw_signatures: collections.Counter[str] = collections.Counter()
        self.state_values: dict[str, str] = {}
        self.redundant_state_changes = 0
        self.buffer_upload_bytes = 0
        self.texture_upload_bytes = 0
        self.frames = 0
        self.frame_draws: list[int] = []
        self.current_frame_draws = 0
        self.current_frame_passes: list[str] = []
        self.pass_sequence_counts: collections.Counter[str] = collections.Counter()
        self.pass_sequence_values: dict[str, list[str]] = {}
        self.pass_transitions: collections.Counter[str] = collections.Counter()
        self.viewports: collections.Counter[str] = collections.Counter()
        self.scissors: collections.Counter[str] = collections.Counter()
        self.last_call = 0
        self.unparsed_call_lines = 0

    def _record_state(self, key: str, value: str) -> None:
        if self.state_values.get(key) == value:
            self.redundant_state_changes += 1
        self.state_values[key] = value

    def _program_label(self, raw: int) -> str:
        return self.normalizer.label("program", raw)

    def _fbo_label(self, raw: int) -> str:
        return self.normalizer.label("framebuffer", raw)

    def _texture_labels(self) -> list[str]:
        labels = {
            self.normalizer.label("texture", raw)
            for raw in self.bound_textures.values()
            if raw not in (None, 0)
        }
        return sorted(labels)

    def _record_draw(self, number: int, function: str, arguments: str) -> None:
        self.category_counts["draws"] += 1
        self.current_frame_draws += 1
        program = self._program_label(self.current_program)
        framebuffer = self._fbo_label(self.current_framebuffer)
        if not self.current_frame_passes or self.current_frame_passes[-1] != framebuffer:
            if self.current_frame_passes:
                self.pass_transitions[f"{self.current_frame_passes[-1]} -> {framebuffer}"] += 1
            self.current_frame_passes.append(framebuffer)
        mode = enum_value(arguments, "mode") or "unspecified"
        permutation = self.program_permutations.get(self.current_program, "unlinked-or-fixed-function")
        textures = self._texture_labels()
        signature_value = json.dumps(
            {
                "framebuffer": framebuffer,
                "program": program,
                "permutation": permutation,
                "function": function,
                "mode": mode,
                "textures": textures,
                "array_buffer": self.normalizer.label("buffer", self.bound_buffers.get("GL_ARRAY_BUFFER", 0)),
                "element_buffer": self.normalizer.label("buffer", self.bound_buffers.get("GL_ELEMENT_ARRAY_BUFFER", 0)),
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        self.draw_signatures[sha256_text(signature_value)] += 1
        record = self.pass_records[framebuffer]
        record.draws += 1
        record.first_call = number if record.first_call is None else record.first_call
        record.last_call = number
        record.programs.add(program)
        record.textures.update(textures)
        record.draw_functions[function] += 1
        record.modes[mode] += 1

    def process(self, line: str) -> None:
        match = CALL_RE.match(line.rstrip("\r\n"))
        if not match:
            if line and line[0].isdigit():
                self.unparsed_call_lines += 1
            return
        number = int(match.group("number"))
        function = match.group("function")
        arguments = match.group("arguments")
        result = match.group("result")
        self.last_call = max(self.last_call, number)
        self.functions[function] += 1

        if function.startswith(STATE_PREFIXES):
            self.category_counts["state_changes"] += 1
        if function in BUFFER_UPLOADS:
            self.category_counts["buffer_uploads"] += 1
            self.buffer_upload_bytes += named_integer(arguments, "size") or 0
        if function.startswith(TEXTURE_UPLOAD_PREFIXES):
            self.category_counts["texture_uploads"] += 1
            blob = re.search(r"\bblob\((\d+)\)", arguments)
            if blob:
                self.texture_upload_bytes += int(blob.group(1))
        if function.startswith(FBO_PREFIXES):
            self.category_counts["framebuffer_operations"] += 1
        if function.startswith(QUERY_READBACK_PREFIXES):
            self.category_counts["queries_readbacks_sync"] += 1
        if function.startswith(FIXED_FUNCTION_PREFIXES):
            self.category_counts["fixed_function_calls"] += 1
        if function.startswith(UNSUPPORTED_PREFIXES):
            self.category_counts["unsupported_initial_release_calls"] += 1

        if function == "glCreateShader":
            shader = parse_integer(result)
            if shader is not None:
                self.normalizer.label("shader", shader)
                self.shader_stage[shader] = enum_value(arguments, "type") or "unknown"
        elif function == "glShaderSource":
            shader = named_integer(arguments, "shader")
            source = decode_shader_source(arguments)
            if shader is not None and source is not None:
                digest = sha256_text(source)
                defines = {
                    name: (value or "")
                    for name, value in DEFINE_RE.findall(source)
                }
                version = VERSION_RE.search(source)
                record = {
                    "sha256": digest,
                    "stage": self.shader_stage.get(shader, "unknown"),
                    "bytes": len(source.encode("utf-8")),
                    "version": version.group(1).strip() if version else None,
                    "defines": dict(sorted(defines.items())),
                    "source": source,
                }
                self.shader_source[shader] = record
                self.shaders_by_hash[digest] = record
        elif function == "glCreateProgram":
            program = parse_integer(result)
            if program is not None:
                self.normalizer.label("program", program)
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
                attached = []
                for shader in sorted(self.program_shaders[program]):
                    source = self.shader_source.get(shader)
                    if source:
                        attached.append({"stage": source["stage"], "sha256": source["sha256"]})
                digest = sha256_text(json.dumps(attached, sort_keys=True, separators=(",", ":")))
                self.program_permutations[program] = digest
                self.permutation_records[digest] = attached
        elif function == "glUseProgram":
            program = named_integer(arguments, "program") or 0
            self._record_state("program", str(program))
            self.current_program = program
            self.normalizer.label("program", program)
        elif function.startswith("glGenBuffers"):
            for raw in generated_ids(arguments, "buffers"):
                self.normalizer.label("buffer", raw)
        elif function.startswith("glGenTextures"):
            for raw in generated_ids(arguments, "textures"):
                self.normalizer.label("texture", raw)
        elif function.startswith("glGenFramebuffers"):
            for raw in generated_ids(arguments, "framebuffers"):
                self.normalizer.label("framebuffer", raw)
        elif function.startswith("glGenRenderbuffers"):
            for raw in generated_ids(arguments, "renderbuffers"):
                self.normalizer.label("renderbuffer", raw)
        elif function == "glBindBuffer":
            target = enum_value(arguments, "target") or "unknown"
            raw = named_integer(arguments, "buffer") or 0
            self._record_state(f"buffer:{target}", str(raw))
            self.bound_buffers[target] = raw
            self.normalizer.label("buffer", raw)
        elif function == "glActiveTexture":
            unit = enum_value(arguments, "texture") or "GL_TEXTURE0"
            self._record_state("active_texture", unit)
            self.active_texture_unit = unit
        elif function == "glBindTexture":
            target = enum_value(arguments, "target") or "unknown"
            raw = named_integer(arguments, "texture") or 0
            key = (self.active_texture_unit, target)
            self._record_state(f"texture:{key}", str(raw))
            self.bound_textures[key] = raw
            self.normalizer.label("texture", raw)
        elif function == "glBindFramebuffer":
            target = enum_value(arguments, "target") or "GL_FRAMEBUFFER"
            raw = named_integer(arguments, "framebuffer") or 0
            self._record_state(f"framebuffer:{target}", str(raw))
            self.normalizer.label("framebuffer", raw)
            if target in ("GL_FRAMEBUFFER", "GL_DRAW_FRAMEBUFFER"):
                self.current_framebuffer = raw
            if target in ("GL_FRAMEBUFFER", "GL_READ_FRAMEBUFFER"):
                self.current_read_framebuffer = raw
        elif function.startswith("glFramebufferTexture"):
            attachment = enum_value(arguments, "attachment") or "unknown"
            raw = named_integer(arguments, "texture") or 0
            fbo = self._fbo_label(self.current_framebuffer)
            self.framebuffer_attachments[fbo][attachment] = self.normalizer.label("texture", raw)
        elif function == "glFramebufferRenderbuffer":
            attachment = enum_value(arguments, "attachment") or "unknown"
            raw = named_integer(arguments, "renderbuffer") or 0
            fbo = self._fbo_label(self.current_framebuffer)
            self.framebuffer_attachments[fbo][attachment] = self.normalizer.label("renderbuffer", raw)
        elif function in ("glViewport", "glScissor"):
            rectangle = ",".join(str(named_integer(arguments, name) or 0) for name in ("x", "y", "width", "height"))
            self._record_state(function, rectangle)
            (self.viewports if function == "glViewport" else self.scissors)[rectangle] += 1

        if is_draw(function):
            self._record_draw(number, function, arguments)

        if function in ("wglSwapBuffers", "SwapBuffers", "glXSwapBuffers", "eglSwapBuffers"):
            self.frames += 1
            self.frame_draws.append(self.current_frame_draws)
            self.current_frame_draws = 0
            sequence_json = json.dumps(self.current_frame_passes, separators=(",", ":"))
            sequence_hash = sha256_text(sequence_json)
            self.pass_sequence_counts[sequence_hash] += 1
            self.pass_sequence_values[sequence_hash] = list(self.current_frame_passes)
            self.current_frame_passes.clear()

    def result(self, dump_exit: int, dump_stderr: str) -> dict[str, object]:
        frame_draws = self.frame_draws
        pass_dependencies = []
        for framebuffer, record in sorted(self.pass_records.items()):
            pass_dependencies.append(
                {
                    "framebuffer": framebuffer,
                    "attachments": dict(sorted(self.framebuffer_attachments.get(framebuffer, {}).items())),
                    "draws": record.draws,
                    "first_call": record.first_call,
                    "last_call": record.last_call,
                    "programs": sorted(record.programs),
                    "sampled_textures": sorted(record.textures),
                    "draw_functions": dict(sorted(record.draw_functions.items())),
                    "modes": dict(sorted(record.modes.items())),
                }
            )
        signatures = [
            {"sha256": digest, "draws": count}
            for digest, count in self.draw_signatures.most_common(128)
        ]
        shaders = []
        for digest, record in sorted(self.shaders_by_hash.items()):
            shaders.append({**record, "sha256": digest})
        pass_order = [
            {
                "sha256": digest,
                "frames": count,
                "framebuffer_order": self.pass_sequence_values[digest],
            }
            for digest, count in self.pass_sequence_counts.most_common(32)
        ]
        return {
            "scene": self.scene,
            "trace": {
                "bytes": self.trace.stat().st_size,
                "sha256": sha256_file(self.trace),
                "raw_trace_tracked": False,
            },
            "dump": {
                "exit_code": dump_exit,
                "stderr": dump_stderr.strip(),
                "last_call_number": self.last_call,
                "unparsed_call_lines": self.unparsed_call_lines,
            },
            "frames": self.frames,
            "draws": self.category_counts["draws"],
            "draws_per_frame": {
                "minimum": min(frame_draws) if frame_draws else 0,
                "median": statistics.median(frame_draws) if frame_draws else 0,
                "maximum": max(frame_draws) if frame_draws else 0,
                "mean": round(statistics.fmean(frame_draws), 3) if frame_draws else 0,
            },
            "categories": dict(sorted(self.category_counts.items())),
            "resource_counts": self.normalizer.counts(),
            "upload_bytes": {
                "buffers": self.buffer_upload_bytes,
                "textures_from_traced_blobs": self.texture_upload_bytes,
            },
            "redundant_state_changes": self.redundant_state_changes,
            "viewport_signatures": dict(self.viewports.most_common()),
            "scissor_signatures": dict(self.scissors.most_common()),
            "function_counts": dict(sorted(self.functions.items())),
            "shader_sources": shaders,
            "program_permutations": sorted(set(self.program_permutations.values())),
            "program_permutation_records": [
                {"sha256": digest, "attached_shaders": attached}
                for digest, attached in sorted(self.permutation_records.items())
            ],
            "pass_dependencies": pass_dependencies,
            "pass_order": {
                "unique_frame_sequences": len(self.pass_sequence_counts),
                "most_common_frame_sequences": pass_order,
                "framebuffer_transition_counts": dict(sorted(self.pass_transitions.items())),
            },
            "draw_signatures": signatures,
            "omitted_draw_signature_count": max(0, len(self.draw_signatures) - len(signatures)),
        }


def replay_trace(apitrace: Path, trace: Path) -> dict[str, object]:
    executable = apitrace.with_name("glretrace.exe" if apitrace.suffix.lower() == ".exe" else "glretrace")
    if not executable.is_file():
        raise RuntimeError(f"glretrace is missing beside apitrace: {executable}")
    replay = subprocess.run(
        [str(executable), "--headless", "--benchmark", str(trace)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    output = "\n".join(part.strip() for part in (replay.stdout, replay.stderr) if part.strip())
    match = re.search(
        r"Rendered\s+(\d+)\s+frames\s+in\s+([0-9.]+)\s+secs,\s+average(?:\s+of)?\s+([0-9.]+)\s+fps",
        output,
    )
    if replay.returncode != 0 or match is None:
        raise RuntimeError(f"headless replay failed for {trace}: {output}")
    return {
        "exit_code": replay.returncode,
        "rendered_frames": int(match.group(1)),
        "expected_forced_stop_eof_warning": "unexpected end of file" in output.lower(),
        "evidence_scope": "capture-host parse/replay sanity only; not PS3 performance evidence",
    }


def analyze_trace(apitrace: Path, scene: str, trace: Path) -> dict[str, object]:
    command = [
        str(apitrace),
        "dump",
        "--color=never",
        "--multiline=false",
        str(trace),
    ]
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    assert process.stdout is not None
    analyzer = TraceAnalyzer(scene, trace)
    for line in process.stdout:
        analyzer.process(line)
    assert process.stderr is not None
    stderr = process.stderr.read()
    exit_code = process.wait()
    if exit_code != 0:
        raise RuntimeError(f"apitrace dump failed for {trace}: {stderr.strip()}")
    result = analyzer.result(exit_code, stderr)
    result["headless_replay"] = replay_trace(apitrace, trace)
    return result


def observed_functions(scenes: Iterable[dict[str, object]], predicate) -> list[str]:
    result: set[str] = set()
    for scene in scenes:
        for function in scene["function_counts"]:  # type: ignore[index]
            if predicate(function):
                result.add(function)
    return sorted(result)


def classify(scenes: list[dict[str, object]]) -> list[dict[str, object]]:
    draws = observed_functions(scenes, is_draw)
    framebuffer = observed_functions(scenes, lambda fn: fn.startswith(FBO_PREFIXES))
    shaders = observed_functions(
        scenes,
        lambda fn: fn in {"glShaderSource", "glCompileShader", "glAttachShader", "glLinkProgram", "glUseProgram"},
    )
    buffers_textures = observed_functions(
        scenes,
        lambda fn: fn in BUFFER_UPLOADS or fn.startswith(TEXTURE_UPLOAD_PREFIXES) or fn in {"glBindBuffer", "glBindTexture"},
    )
    sync = observed_functions(scenes, lambda fn: fn.startswith(QUERY_READBACK_PREFIXES))
    fixed = observed_functions(scenes, lambda fn: fn.startswith(FIXED_FUNCTION_PREFIXES))
    unsupported = observed_functions(scenes, lambda fn: fn.startswith(UNSUPPORTED_PREFIXES))
    return [
        {
            "classification": "required_native_feature",
            "feature": "draw submission, render targets, resources, and shader binding",
            "observed_functions": sorted(set(draws + framebuffer + shaders + buffers_textures)),
            "disposition": "represent in the retained renderer membrane and lower to native RSX commands",
        },
        {
            "classification": "eliminable_redundant_state",
            "feature": "repeated bindings and state assignments",
            "observed_count": sum(int(scene["redundant_state_changes"]) for scene in scenes),
            "disposition": "deduplicate before RSX command emission",
        },
        {
            "classification": "preprocessable_by_content_tool",
            "feature": "desktop shader compilation plus static texture and mesh preparation",
            "observed_functions": sorted(set(shaders + buffers_textures)),
            "disposition": "compile shader permutations offline and preprocess static resources; keep dynamic update paths explicit",
        },
        {
            "classification": "emulatable_through_bounded_membrane",
            "feature": "fixed-function compatibility state, readback, query, and synchronization",
            "observed_functions": sorted(set(fixed + sync)),
            "disposition": "translate the observed bounded subset; reject unclassified calls instead of exposing desktop GL",
        },
        {
            "classification": "better_expressed_via_direct_render_records",
            "feature": "per-draw state, uniform changes, resource bindings, and pass order",
            "observed_functions": observed_functions(
                scenes,
                lambda fn: is_draw(fn) or fn.startswith(STATE_PREFIXES) or fn.startswith("glUniform"),
            ),
            "disposition": "emit compact immutable render records rather than replaying an OpenGL call stream",
        },
        {
            "classification": "unsupported_initial_release_feature",
            "feature": "desktop compute, tessellation, indirect draw, and GL multiview entry points",
            "observed_functions": unsupported,
            "disposition": "none observed in the corpus"
            if not unsupported
            else "replace observed water-ripple compute dispatch with OpenMW's pinned fragment-render fallback; exclude any other such entry point",
        },
    ]


def water_ripple_fallback(repository: Path, scenes: list[dict[str, object]]) -> dict[str, object]:
    dispatch_count = sum(int(scene["function_counts"].get("glDispatchCompute", 0)) for scene in scenes)  # type: ignore[union-attr]
    compute_shaders = sorted(
        {
            shader["sha256"]
            for scene in scenes
            for shader in scene["shader_sources"]
            if shader["stage"] == "GL_COMPUTE_SHADER"
        }
    )
    source_paths = [
        "upstream/openmw/apps/openmw/mwrender/ripples.cpp",
        "upstream/openmw/files/shaders/compatibility/fullscreen_tri.vert",
        "upstream/openmw/files/shaders/compatibility/ripples_blobber.frag",
        "upstream/openmw/files/shaders/compatibility/ripples_simulate.frag",
    ]
    sources = []
    for relative in source_paths:
        path = repository / relative
        sources.append(
            {
                "path": relative,
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    return {
        "compute_dispatches_observed": dispatch_count,
        "compute_shader_source_sha256": compute_shaders,
        "observed_role": "two-pass 1024x1024 RGBA16F water-ripple ping-pong simulation",
        "ps3_disposition": "force the existing fullscreen-triangle fragment/FBO fallback; preserve the feature without RSX compute support",
        "pinned_fallback_sources": sources,
    }


def eye_comparison(scenes: list[dict[str, object]]) -> dict[str, object]:
    by_name = {str(scene["scene"]): scene for scene in scenes}
    mono = by_name.get("exterior")
    stereo = by_name.get("exterior_stereo")
    if mono is None or stereo is None:
        return {"status": "not_available", "reason": "exterior and exterior_stereo traces are both required"}
    mono_median = float(mono["draws_per_frame"]["median"])  # type: ignore[index]
    stereo_median = float(stereo["draws_per_frame"]["median"])  # type: ignore[index]
    ratio = stereo_median / mono_median if mono_median else 0.0
    stereo_viewports = stereo["viewport_signatures"]  # type: ignore[index]
    half_width_viewports = sorted(
        signature for signature in stereo_viewports if signature.split(",")[2] == "320"
    )
    return {
        "status": "observed",
        "desktop_stereo_mode": "OSG horizontal split; multiview disabled",
        "mono_median_draws_per_frame": mono_median,
        "stereo_median_draws_per_frame": stereo_median,
        "stereo_to_mono_draw_ratio": round(ratio, 3),
        "half_width_viewports": half_width_viewports,
        "two_eye_behavior_detected": bool(half_width_viewports and ratio > 1.5),
        "scope": "desktop renderer behavior only; not PS3 frame-packed HDMI evidence",
    }


def render_markdown(report: dict[str, object]) -> str:
    scenes = report["scenes"]
    lines = [
        "# WP-110 desktop renderer trace corpus",
        "",
        "Status: `complete`; evidence level: `desktop_trace_verified`.",
        "",
        "The corpus uses exact OpenMW 0.51.0 revision `f4bec41444` and apitrace 14.0. Raw traces and legal game data are local-only; this report contains hashes and normalized renderer evidence.",
        "",
        "| Scene | Trace bytes | Frames | Draws | Median draws/frame | Shader sources | Permutations |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for scene in scenes:
        lines.append(
            f"| `{scene['scene']}` | {scene['trace']['bytes']} | {scene['frames']} | {scene['draws']} | "
            f"{scene['draws_per_frame']['median']} | {len(scene['shader_sources'])} | {len(scene['program_permutations'])} |"
        )
    lines.extend(["", "## Eye behavior", ""])
    eye = report["eye_comparison"]
    if eye["status"] == "observed":
        lines.append(
            f"Desktop horizontal-split stereo records a median draw ratio of `{eye['stereo_to_mono_draw_ratio']}` versus mono. "
            f"Two-eye behavior detected: `{str(eye['two_eye_behavior_detected']).lower()}`. This does not validate PS3 HDMI frame packing."
        )
    else:
        lines.append(f"Not available: {eye['reason']}.")
    lines.extend(["", "## Feature disposition", ""])
    for item in report["feature_classification"]:
        evidence = item.get("observed_functions", [])
        evidence_count = item.get("observed_count", len(evidence))
        lines.append(
            f"- `{item['classification']}` — {item['feature']}. {item['disposition']}. "
            f"Observed evidence count: {evidence_count}."
        )
    ripple = report["water_ripple_fallback"]
    lines.extend(
        [
            "",
            "## Compute-path finding",
            "",
            f"The exterior corpus observed `{ripple['compute_dispatches_observed']}` compute dispatches from the water-ripple simulation. "
            "This is not a feature cut: pinned OpenMW already contains a fullscreen-triangle fragment/FBO fallback, which is the selected PS3 path.",
        ]
    )
    lines.extend(
        [
            "",
            "## Evidence boundary",
            "",
            "Headless replay proves that each bounded trace is parseable and replayable on the capture host. It is not a PS3 timing result, a physical-console test, or proof of frame-packed HDMI output. The raw `.trace` files are intentionally ignored and may be regenerated with `scripts/capture-openmw-trace.ps1`.",
            "",
        ]
    )
    return "\n".join(lines)


def parse_scene(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("scene must be NAME=TRACE")
    name, raw_path = value.split("=", 1)
    if not name or not raw_path:
        raise argparse.ArgumentTypeError("scene must be NAME=TRACE")
    path = Path(raw_path).resolve()
    if not path.is_file():
        raise argparse.ArgumentTypeError(f"trace does not exist: {path}")
    return name.replace("-", "_"), path


def main() -> int:
    repository = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--apitrace", type=Path, required=True)
    parser.add_argument("--scene", action="append", type=parse_scene, required=True, help="NAME=TRACE")
    parser.add_argument("--output-json", type=Path, default=repository / "reports/renderer/wp110-desktop-trace.json")
    parser.add_argument("--output-md", type=Path, default=repository / "reports/renderer/wp110-desktop-trace.md")
    parser.add_argument("--output-shaders", type=Path, default=repository / "reports/renderer/wp110-shader-corpus.json")
    args = parser.parse_args()

    apitrace = args.apitrace.resolve()
    if not apitrace.is_file():
        parser.error(f"apitrace does not exist: {apitrace}")
    version = subprocess.run(
        [str(apitrace), "version"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True
    ).stdout.strip()
    if version != "apitrace 14.0":
        parser.error(f"expected apitrace 14.0, got {version!r}")

    scenes = []
    for name, trace in args.scene:
        print(f"Inspecting {name}: {trace}", file=sys.stderr, flush=True)
        scenes.append(analyze_trace(apitrace, name, trace))

    shader_records: dict[str, dict[str, object]] = {}
    for scene in scenes:
        for shader in scene["shader_sources"]:
            shader_records[str(shader["sha256"])] = dict(shader)
    all_shader_hashes = sorted(shader_records)
    all_permutations = sorted(
        {
            permutation
            for scene in scenes
            for permutation in scene["program_permutations"]
        }
    )
    permutation_records: dict[str, dict[str, object]] = {}
    for scene in scenes:
        for permutation in scene["program_permutation_records"]:
            permutation_records[str(permutation["sha256"])] = dict(permutation)

    shader_corpus = {
        "schema_version": 1,
        "work_package": "WP-110",
        "openmw_commit": "f4bec41444214a7903bebd178389ca22ca13f646",
        "source_encoding": "UTF-8",
        "shaders": [shader_records[digest] for digest in all_shader_hashes],
        "program_permutations": [permutation_records[digest] for digest in sorted(permutation_records)],
    }
    args.output_shaders.parent.mkdir(parents=True, exist_ok=True)
    write_text_lf(args.output_shaders, json.dumps(shader_corpus, indent=2) + "\n")
    for scene in scenes:
        for shader in scene["shader_sources"]:
            del shader["source"]
    report = {
        "schema_version": 1,
        "work_package": "WP-110",
        "status": "complete",
        "evidence_level": "desktop_trace_verified",
        "wp110_complete": True,
        "runtime": {
            "openmw_version": "0.51.0",
            "openmw_revision": "f4bec41444",
            "openmw_commit": "f4bec41444214a7903bebd178389ca22ca13f646",
            "apitrace_version": "14.0",
            "lock": "config/desktop-trace-lock.json",
        },
        "capture_policy": {
            "deterministic_time": True,
            "resolution": [640, 480],
            "raw_traces_tracked": False,
            "legal_game_data_tracked": False,
            "forced_stop_expected": True,
        },
        "scenes": scenes,
        "corpus": {
            "shader_corpus": str(args.output_shaders.resolve().relative_to(repository)).replace("\\", "/"),
            "shader_corpus_sha256": sha256_file(args.output_shaders),
            "unique_shader_source_sha256": all_shader_hashes,
            "unique_shader_sources": len(all_shader_hashes),
            "unique_program_permutation_sha256": all_permutations,
            "unique_program_permutations": len(all_permutations),
        },
        "eye_comparison": eye_comparison(scenes),
        "feature_classification": classify(scenes),
        "water_ripple_fallback": water_ripple_fallback(repository, scenes),
        "next_gate": "feed the normalized shader/permutation manifest into WP-120 and record Cg compiler flags plus microcode hashes",
        "hardware_status": "not_tested",
        "hardware_test_required_now": False,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    write_text_lf(args.output_json, json.dumps(report, indent=2) + "\n")
    write_text_lf(args.output_md, render_markdown(report))
    print(json.dumps({"status": report["status"], "scenes": len(scenes), "shaders": len(all_shader_hashes), "permutations": len(all_permutations)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
