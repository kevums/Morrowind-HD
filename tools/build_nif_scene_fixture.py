#!/usr/bin/env python3
"""Build a cache-only PS3 fixture and reference image from exported NIF JSON."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


FNV_OFFSET = 14695981039346656037
FNV_PRIME = 1099511628211


def fnv1a64(data: bytes) -> int:
    value = FNV_OFFSET
    for byte in data:
        value ^= byte
        value = (value * FNV_PRIME) & 0xFFFFFFFFFFFFFFFF
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cpp_float(value: float) -> str:
    if not math.isfinite(value):
        raise ValueError("fixture contains a non-finite float")
    if value == 0.0:
        return "0.0F"
    text = f"{value:.9g}"
    if "." not in text and "e" not in text.lower():
        text += ".0"
    return text + "F"


def cpp_u64(value: int) -> str:
    return f"0x{value:016x}ULL"


def resolve_texture(root: Path, candidate: str) -> Path:
    direct = root.joinpath(*Path(candidate).parts)
    if direct.is_file():
        return direct
    current = root
    for component in Path(candidate).parts:
        matches = [path for path in current.iterdir() if path.name.casefold() == component.casefold()]
        if len(matches) != 1:
            raise FileNotFoundError(f"unable to resolve texture {candidate!r} below {root}")
        current = matches[0]
    if not current.is_file():
        raise FileNotFoundError(f"resolved texture is not a file: {current}")
    return current


@dataclass(frozen=True)
class Texture:
    candidate: str
    path: Path
    rgba: np.ndarray
    pixel_offset: int

    @property
    def width(self) -> int:
        return int(self.rgba.shape[1])

    @property
    def height(self) -> int:
        return int(self.rgba.shape[0])


@dataclass(frozen=True)
class AtlasRegion:
    candidate: str
    x: int
    y: int
    width: int
    height: int
    tile_min_u: int
    tile_min_v: int
    tile_count_u: int
    tile_count_v: int


def load_textures(document: dict[str, Any], root: Path) -> tuple[list[Texture], dict[str, int]]:
    textures: list[Texture] = []
    lookup: dict[str, int] = {}
    pixel_cursor = 0
    for shape in document["shapes"]:
        if not shape["renderable"]:
            continue
        candidate = shape["texture_candidate"]
        if candidate in lookup:
            continue
        path = resolve_texture(root, candidate)
        rgba = np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)
        if rgba.ndim != 3 or rgba.shape[2] != 4:
            raise ValueError(f"texture did not decode as RGBA: {path}")
        pixel_cursor = (pixel_cursor + 31) & ~31
        lookup[candidate] = len(textures)
        textures.append(Texture(candidate, path, rgba, pixel_cursor))
        pixel_cursor += int(rgba.shape[0] * rgba.shape[1])
    return textures, lookup


def hash_floats(values: list[float], digest: Any) -> None:
    for value in values:
        digest.update(struct.pack(">f", float(value)))


def hash_geometry(vertices: list[list[float]], indices: list[int]) -> str:
    digest = hashlib.sha256()
    for vertex in vertices:
        hash_floats(vertex, digest)
    for index in indices:
        digest.update(struct.pack(">H", index))
    return digest.hexdigest()


def build_arrays(
    document: dict[str, Any], texture_lookup: dict[str, int], shader_permutation: str
) -> tuple[list[dict[str, Any]], list[list[float]], list[int]]:
    shapes: list[dict[str, Any]] = []
    vertices: list[list[float]] = []
    indices: list[int] = []
    program_key = fnv1a64(shader_permutation.encode("ascii"))
    for source_index, shape in enumerate(document["shapes"]):
        if not shape["renderable"]:
            continue
        shape_name = shape.get("name", f"shape_{source_index}")
        if not shape.get("depth_test") or not shape.get("depth_write"):
            raise ValueError(f"WP130 opaque batch requires depth test/write: {shape_name}")
        if int(shape.get("depth_function", -1)) != 3:
            raise ValueError(f"WP130 opaque batch requires NIF LEQUAL depth state: {shape_name}")
        if int(shape.get("texture_apply_mode", -1)) != 2:
            raise ValueError(f"WP130 opaque batch requires texture apply mode 2: {shape_name}")
        if bool(shape["alpha_test"]) or int(shape["alpha_threshold"]) != 0:
            raise ValueError(f"WP130 opaque batch does not accept alpha-tested shapes: {shape_name}")
        if not math.isclose(float(shape["material"]["alpha"]), 1.0, abs_tol=1e-6):
            raise ValueError(f"WP130 opaque batch requires material alpha 1: {shape_name}")
        first_vertex = len(vertices)
        first_index = len(indices)
        for position, normal, uv, color in zip(
            shape["vertices"], shape["normals"], shape["uvs"], shape["colors"], strict=True
        ):
            vertex = [*position, 1.0, *normal, *uv, *color]
            if len(vertex) != 13:
                raise ValueError("unexpected exported vertex width")
            vertices.append([float(value) for value in vertex])
        for triangle in shape["triangles"]:
            for index in triangle:
                if not 0 <= index < len(shape["vertices"]):
                    raise ValueError("triangle index exceeds shape vertex count")
                global_index = first_vertex + int(index)
                if global_index > 0xFFFF:
                    raise ValueError("WP130 fixture requires 16-bit global indices")
                indices.append(global_index)

        material = shape["material"]
        texture_index = texture_lookup[shape["texture_candidate"]]
        draw_state = {
            "material": material,
            "depth_compare": "less_equal",
            "alpha_test": bool(shape["alpha_test"]),
            "alpha_threshold": int(shape["alpha_threshold"]),
        }
        material_key = fnv1a64(
            json.dumps(draw_state, sort_keys=True, separators=(",", ":")).encode("utf-8")
        )
        mesh_key = fnv1a64(
            f"{source_index}:{first_vertex}:{len(shape['vertices'])}:{first_index}:{len(shape['triangles']) * 3}".encode(
                "ascii"
            )
        )
        shapes.append(
            {
                "first_vertex": first_vertex,
                "vertex_count": len(shape["vertices"]),
                "first_index": first_index,
                "index_count": len(shape["triangles"]) * 3,
                "texture_index": texture_index,
                "alpha_test": bool(shape["alpha_test"]),
                "alpha_threshold": int(shape["alpha_threshold"]),
                "depth_compare": 1,
                "material": material,
                "pass_key": fnv1a64(b"opaque_world"),
                "program_key": program_key,
                "material_key": material_key,
                "mesh_key": mesh_key,
            }
        )
    if not shapes:
        raise ValueError("no renderable shapes reached the WP130 opaque batch")
    if any(shape["material_key"] != shapes[0]["material_key"] for shape in shapes[1:]):
        raise ValueError("WP130 fixture requires one shared opaque material batch")
    return shapes, vertices, indices


def build_repeat_atlas(
    document: dict[str, Any],
    source_textures: list[Texture],
    texture_lookup: dict[str, int],
    shapes: list[dict[str, Any]],
    vertices: list[list[float]],
) -> tuple[Texture, list[AtlasRegion]]:
    renderable = [shape for shape in document["shapes"] if shape["renderable"]]
    if len(renderable) != len(shapes):
        raise ValueError("renderable shape count changed while building the atlas")

    pending: list[tuple[Texture, np.ndarray, int, int, int, int]] = []
    for source_shape in renderable:
        source = source_textures[texture_lookup[source_shape["texture_candidate"]]]
        uvs = np.asarray(source_shape["uvs"], dtype=np.float64)
        tile_min_u = math.floor(float(uvs[:, 0].min()))
        tile_min_v = math.floor(float(uvs[:, 1].min()))
        tile_max_u = max(tile_min_u + 1, math.ceil(float(uvs[:, 0].max())))
        tile_max_v = max(tile_min_v + 1, math.ceil(float(uvs[:, 1].max())))
        tile_count_u = tile_max_u - tile_min_u
        tile_count_v = tile_max_v - tile_min_v
        tiled = np.tile(source.rgba, (tile_count_v, tile_count_u, 1))
        pending.append((source, tiled, tile_min_u, tile_min_v, tile_count_u, tile_count_v))

    raw_width = sum(int(tiled.shape[1]) + 2 for _, tiled, *_ in pending)
    atlas_width = (raw_width + 15) & ~15
    atlas_height = max(int(tiled.shape[0]) + 2 for _, tiled, *_ in pending)
    if atlas_width > 0xFFFF or atlas_height > 0xFFFF:
        raise ValueError("WP130 atlas dimensions exceed the RSX 16-bit texture fields")
    atlas_rgba = np.zeros((atlas_height, atlas_width, 4), dtype=np.uint8)
    regions: list[AtlasRegion] = []
    cursor_x = 0
    for shape, (source, tiled, tile_min_u, tile_min_v, tile_count_u, tile_count_v) in zip(
        shapes, pending, strict=True
    ):
        tiled_height, tiled_width = int(tiled.shape[0]), int(tiled.shape[1])
        content_x = cursor_x + 1
        content_y = 1
        atlas_rgba[content_y : content_y + tiled_height,
                   content_x : content_x + tiled_width] = tiled
        atlas_rgba[0, content_x : content_x + tiled_width] = tiled[-1, :, :]
        atlas_rgba[content_y + tiled_height,
                   content_x : content_x + tiled_width] = tiled[0, :, :]
        atlas_rgba[content_y : content_y + tiled_height, cursor_x] = tiled[:, -1, :]
        atlas_rgba[content_y : content_y + tiled_height,
                   content_x + tiled_width] = tiled[:, 0, :]
        atlas_rgba[0, cursor_x] = tiled[-1, -1, :]
        atlas_rgba[0, content_x + tiled_width] = tiled[-1, 0, :]
        atlas_rgba[content_y + tiled_height, cursor_x] = tiled[0, -1, :]
        atlas_rgba[content_y + tiled_height,
                   content_x + tiled_width] = tiled[0, 0, :]

        first_vertex = shape["first_vertex"]
        for local_index in range(shape["vertex_count"]):
            vertex = vertices[first_vertex + local_index]
            vertex[7] = (
                content_x + (vertex[7] - tile_min_u) * source.width
            ) / atlas_width
            vertex[8] = (
                content_y + (vertex[8] - tile_min_v) * source.height
            ) / atlas_height
        shape["texture_index"] = 0
        regions.append(
            AtlasRegion(
                source.candidate,
                cursor_x,
                0,
                tiled_width + 2,
                tiled_height + 2,
                tile_min_u,
                tile_min_v,
                tile_count_u,
                tile_count_v,
            )
        )
        cursor_x += tiled_width + 2

    return Texture("__wp130_repeat_atlas__", Path(), atlas_rgba, 0), regions


def argb_pixels(textures: list[Texture]) -> list[int]:
    pixels: list[int] = []
    for texture in textures:
        while len(pixels) < texture.pixel_offset:
            pixels.append(0)
        for red, green, blue, alpha in texture.rgba.reshape(-1, 4):
            pixels.append((int(alpha) << 24) | (int(red) << 16) | (int(green) << 8) | int(blue))
    return pixels


def write_header(
    output: Path,
    source_sha: str,
    shader_permutation: str,
    summary: dict[str, int],
    shapes: list[dict[str, Any]],
    vertices: list[list[float]],
    indices: list[int],
    textures: list[Texture],
    pixels: list[int],
    content_hash: str,
) -> None:
    positions = np.asarray([vertex[0:3] for vertex in vertices], dtype=np.float64)
    target = (positions.min(axis=0) + positions.max(axis=0)) * 0.5
    radius = max(
        float(np.linalg.norm(positions.max(axis=0) - positions.min(axis=0))) * 0.5,
        1.0,
    )
    eye = target + np.asarray([1.55, -2.2, 1.25]) * radius
    lines = [
        "// Generated cache-only fixture. Do not commit.",
        "#pragma once",
        "#include <array>",
        "#include \"NifSceneFixtureTypes.hpp\"",
        "namespace OpenMWPS3::Content::Generated",
        "{",
        f"inline constexpr std::array<NifSceneVertex, {len(vertices)}> Vertices = {{{{",
    ]
    for vertex in vertices:
        position = ", ".join(cpp_float(value) for value in vertex[0:4])
        normal = ", ".join(cpp_float(value) for value in vertex[4:7])
        texcoord = ", ".join(cpp_float(value) for value in vertex[7:9])
        color = ", ".join(cpp_float(value) for value in vertex[9:13])
        lines.append(f"    {{{{{position}}}, {{{normal}}}, {{{texcoord}}}, {{{color}}}}},")
    lines.extend(["}};", f"inline constexpr std::array<std::uint16_t, {len(indices)}> Indices = {{{{"])
    for cursor in range(0, len(indices), 24):
        lines.append("    " + ", ".join(str(value) for value in indices[cursor : cursor + 24]) + ",")
    lines.extend(["}};", f"inline constexpr std::array<NifSceneTexture, {len(textures)}> Textures = {{{{"])
    for texture in textures:
        lines.append(
            f"    {{{texture.width}, {texture.height}, {texture.pixel_offset}, {texture.width * 4}}},"
        )
    lines.extend(["}};", f"inline constexpr std::array<std::uint32_t, {len(pixels)}> TexturePixels = {{{{"])
    for cursor in range(0, len(pixels), 12):
        lines.append("    " + ", ".join(f"0x{value:08x}U" for value in pixels[cursor : cursor + 12]) + ",")
    lines.extend(["}};", f"inline constexpr std::array<NifSceneShape, {len(shapes)}> Shapes = {{{{"])
    for shape in shapes:
        material = shape["material"]
        ambient = [*material["ambient"], material["alpha"]]
        diffuse = [*material["diffuse"], material["alpha"]]
        emission = material["emissive"]
        specular = [*material["specular"], 1.0]
        vector = lambda values: "{" + ", ".join(cpp_float(float(value)) for value in values) + "}"
        lines.append(
            "    {"
            f"{shape['first_vertex']}, {shape['vertex_count']}, {shape['first_index']}, {shape['index_count']}, "
            f"{shape['texture_index']}, {shape['alpha_threshold']}, "
            f"{'true' if shape['alpha_test'] else 'false'}, {shape['depth_compare']}, "
            f"{vector(ambient)}, {vector(diffuse)}, {vector(emission)}, {vector(specular)}, "
            f"{cpp_float(float(material['shininess']))}, {cpp_u64(shape['pass_key'])}, "
            f"{cpp_u64(shape['program_key'])}, {cpp_u64(shape['material_key'])}, {cpp_u64(shape['mesh_key'])}"
            "},"
        )
    shared = shapes[0]
    material = shared["material"]
    ambient = [*material["ambient"], material["alpha"]]
    diffuse = [*material["diffuse"], material["alpha"]]
    emission = material["emissive"]
    specular = [*material["specular"], 1.0]
    vector = lambda values: "{" + ", ".join(cpp_float(float(value)) for value in values) + "}"
    lines.extend(
        [
            "}};",
            "inline constexpr std::array<NifSceneBatch, 1> Batches = {{",
            "    {"
            f"0, {len(vertices)}, 0, {len(indices)}, 0, true, "
            f"{vector(ambient)}, {vector(diffuse)}, {vector(emission)}, {vector(specular)}, "
            f"{cpp_float(float(material['shininess']))}, {cpp_u64(shared['material_key'])}"
            "},",
            "}};",
            "inline constexpr std::array<NifSceneLight, 1> Lights = {{",
            "    {{0.35F, -0.55F, 0.76F, 0.0F}, {0.0F, 0.0F, 0.0F, 0.0F}, "
            "{0.83F, 0.83F, 0.83F, 1.0F}, {0.0F, 0.0F, 0.0F, 0.0F}, "
            "{1.0F, 0.0F, 0.0F, 1000.0F}},",
            "}};",
            "inline constexpr NifSceneEnvironment Scene = {",
            f"    {vector(eye)}, {vector(target)},",
            "    {0.27F, 0.27F, 0.27F, 0.0F}, {0.055F, 0.045F, 0.04F, 1.0F},",
            f"    42.0F, 1.0F, {cpp_float(radius * 12.0)}",
            "};",
        ]
    )
    content_hash_u64 = int(content_hash[:16], 16)
    lines.extend(
        [
            "inline constexpr NifSceneFixtureSummary Summary = {",
            f'    "{source_sha}",',
            f'    "{shader_permutation}",',
            f"    {summary['source_shapes']}, {summary['rendered_shapes']}, {summary['excluded_shapes']},",
            f"    {len(vertices)}, {len(indices)}, {len(textures)}, 1, 1, {len(pixels)},",
            f"    {len(vertices) * 52}, {len(indices) * 2}, {len(pixels) * 4}, {cpp_u64(content_hash_u64)}",
            "};",
            "}",
            "",
        ]
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def normalize(vector: np.ndarray) -> np.ndarray:
    length = float(np.linalg.norm(vector))
    if length < 1e-9:
        return vector
    return vector / length


def render_reference(
    output: Path,
    shapes: list[dict[str, Any]],
    vertices: list[list[float]],
    indices: list[int],
    textures: list[Texture],
    width: int = 640,
    height: int = 360,
) -> None:
    positions = np.asarray([vertex[0:3] for vertex in vertices], dtype=np.float64)
    target = (positions.min(axis=0) + positions.max(axis=0)) * 0.5
    radius = float(np.linalg.norm(positions.max(axis=0) - positions.min(axis=0))) * 0.5
    camera = target + np.asarray([1.55, -2.2, 1.25]) * max(radius, 1.0)
    forward = normalize(target - camera)
    right = normalize(np.cross(forward, np.asarray([0.0, 0.0, 1.0])))
    up = normalize(np.cross(right, forward))
    f = 1.0 / math.tan(math.radians(42.0) * 0.5)

    framebuffer = np.zeros((height, width, 3), dtype=np.float64)
    framebuffer[:, :, :] = np.asarray([0.055, 0.045, 0.04])
    depth = np.full((height, width), np.inf, dtype=np.float64)
    light_direction = normalize(np.asarray([0.35, -0.55, 0.76]))

    for shape in shapes:
        texture = textures[shape["texture_index"]].rgba
        first_index = shape["first_index"]
        material = shape["material"]
        for offset in range(first_index, first_index + shape["index_count"], 3):
            source = [vertices[index] for index in indices[offset : offset + 3]]
            world = np.asarray([vertex[0:3] for vertex in source], dtype=np.float64)
            relative = world - camera
            view_x = relative @ right
            view_y = relative @ up
            view_z = relative @ forward
            if np.any(view_z <= 0.01):
                continue
            screen_x = (view_x / view_z * f / (width / height) * 0.5 + 0.5) * (width - 1)
            screen_y = (0.5 - view_y / view_z * f * 0.5) * (height - 1)
            min_x = max(0, int(math.floor(float(screen_x.min()))))
            max_x = min(width - 1, int(math.ceil(float(screen_x.max()))))
            min_y = max(0, int(math.floor(float(screen_y.min()))))
            max_y = min(height - 1, int(math.ceil(float(screen_y.max()))))
            if min_x > max_x or min_y > max_y:
                continue
            area = (screen_x[1] - screen_x[0]) * (screen_y[2] - screen_y[0]) - (
                screen_y[1] - screen_y[0]
            ) * (screen_x[2] - screen_x[0])
            if abs(area) < 1e-9:
                continue
            grid_x, grid_y = np.meshgrid(
                np.arange(min_x, max_x + 1, dtype=np.float64) + 0.5,
                np.arange(min_y, max_y + 1, dtype=np.float64) + 0.5,
            )
            w0 = ((screen_x[1] - grid_x) * (screen_y[2] - grid_y) - (screen_y[1] - grid_y) * (screen_x[2] - grid_x)) / area
            w1 = ((screen_x[2] - grid_x) * (screen_y[0] - grid_y) - (screen_y[2] - grid_y) * (screen_x[0] - grid_x)) / area
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            inverse_z = w0 / view_z[0] + w1 / view_z[1] + w2 / view_z[2]
            pixel_depth = 1.0 / inverse_z
            target_depth = depth[min_y : max_y + 1, min_x : max_x + 1]
            # Match the direct record's LEQUAL state. Morrowind commonly layers
            # detail geometry directly over a coplanar base surface.
            inside &= pixel_depth <= target_depth + 1e-7
            if not np.any(inside):
                continue
            perspective = np.stack(
                [w0 / view_z[0], w1 / view_z[1], w2 / view_z[2]], axis=-1
            ) / inverse_z[:, :, None]
            uv = np.asarray([vertex[7:9] for vertex in source], dtype=np.float64)
            interpolated_uv = np.einsum("...i,ij->...j", perspective, uv)
            texture_x = np.floor(np.mod(interpolated_uv[:, :, 0], 1.0) * texture.shape[1]).astype(int)
            texture_y = np.floor(np.mod(interpolated_uv[:, :, 1], 1.0) * texture.shape[0]).astype(int)
            texture_x = np.clip(texture_x, 0, texture.shape[1] - 1)
            texture_y = np.clip(texture_y, 0, texture.shape[0] - 1)
            texel = texture[texture_y, texture_x, :3].astype(np.float64) / 255.0
            normals = np.asarray([vertex[4:7] for vertex in source], dtype=np.float64)
            interpolated_normal = np.einsum("...i,ij->...j", perspective, normals)
            normal_length = np.linalg.norm(interpolated_normal, axis=2, keepdims=True)
            interpolated_normal /= np.maximum(normal_length, 1e-9)
            diffuse_light = np.maximum(0.0, interpolated_normal @ light_direction)
            brightness = np.clip(0.27 + 0.83 * diffuse_light, 0.0, 1.0)
            diffuse = np.asarray(material["diffuse"], dtype=np.float64)
            vertex_colors = np.asarray([vertex[9:12] for vertex in source], dtype=np.float64)
            interpolated_color = np.einsum("...i,ij->...j", perspective, vertex_colors)
            color = (
                texel
                * diffuse[None, None, :]
                * brightness[:, :, None]
                * interpolated_color
            )
            target_color = framebuffer[min_y : max_y + 1, min_x : max_x + 1]
            target_color[inside] = color[inside]
            target_depth[inside] = pixel_depth[inside]

    image = Image.fromarray(np.clip(framebuffer * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB")
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("export_json", type=Path)
    parser.add_argument("texture_root", type=Path)
    parser.add_argument("source_nif", type=Path)
    parser.add_argument("--shader-pack", type=Path, required=True)
    parser.add_argument("--output-header", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--reference-image", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    document = json.loads(args.export_json.read_text(encoding="utf-8"))
    if document.get("schema") != 1:
        raise ValueError("unsupported NIF export schema")
    shader_pack = json.loads(args.shader_pack.read_text(encoding="utf-8"))
    world = next(program for program in shader_pack["programs"] if program["name"] == "world_lit")
    if len(world["openmw_permutations"]) != 1:
        raise ValueError("world_lit must have exactly one certified permutation")
    shader_permutation = world["openmw_permutations"][0]
    source_textures, texture_lookup = load_textures(document, args.texture_root)
    shapes, vertices, indices = build_arrays(document, texture_lookup, shader_permutation)
    atlas, atlas_regions = build_repeat_atlas(
        document, source_textures, texture_lookup, shapes, vertices
    )
    textures = [atlas]
    geometry_hash = hash_geometry(vertices, indices)
    pixels = argb_pixels(textures)
    source_sha = sha256(args.source_nif)
    write_header(
        args.output_header,
        source_sha,
        shader_permutation,
        document["summary"],
        shapes,
        vertices,
        indices,
        textures,
        pixels,
        geometry_hash,
    )
    render_reference(args.reference_image, shapes, vertices, indices, textures)
    manifest = {
        "schema": 1,
        "asset_policy": "cache_only_no_redistribution",
        "source": {
            "name": document["source_name"],
            "sha256": source_sha,
            "nif_version": document["nif_version"],
        },
        "export": {
            "sha256": sha256(args.export_json),
            "summary": document["summary"],
            "timing": document["timing"],
            "geometry_sha256": geometry_hash,
        },
        "shader": {"name": "world_lit", "permutation_sha256": shader_permutation},
        "runtime_payload": {
            "shapes": len(shapes),
            "vertices": len(vertices),
            "indices": len(indices),
            "textures": len(textures),
            "vertex_bytes": len(vertices) * 52,
            "index_bytes": len(indices) * 2,
            "texture_bytes": len(pixels) * 4,
            "header_sha256": sha256(args.output_header),
            "atlas": {
                "width": atlas.width,
                "height": atlas.height,
                "rgba_sha256": hashlib.sha256(atlas.rgba.tobytes()).hexdigest(),
                "regions": [
                    {
                        "candidate": region.candidate,
                        "x": region.x,
                        "y": region.y,
                        "width": region.width,
                        "height": region.height,
                        "tile_min_u": region.tile_min_u,
                        "tile_min_v": region.tile_min_v,
                        "tile_count_u": region.tile_count_u,
                        "tile_count_v": region.tile_count_v,
                    }
                    for region in atlas_regions
                ],
            },
        },
        "textures": [
            {
                "candidate": texture.candidate,
                "sha256": sha256(texture.path),
                "width": texture.width,
                "height": texture.height,
            }
            for texture in source_textures
        ],
        "reference_image": {
            "sha256": sha256(args.reference_image),
            "width": 640,
            "height": 360,
        },
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        "OPENMW_PS3_NIF_FIXTURE "
        f"shapes={len(shapes)} vertices={len(vertices)} indices={len(indices)} "
        f"textures={len(textures)} payload_bytes={len(vertices) * 52 + len(indices) * 2 + len(pixels) * 4}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
