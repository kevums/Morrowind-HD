#!/usr/bin/env python3
"""Build a cache-only, placed and point-lit interior fixture from NIF exports."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from build_nif_scene_fixture import (
    Texture,
    argb_pixels,
    cpp_float,
    cpp_u64,
    fnv1a64,
    hash_geometry,
    normalize,
    resolve_texture,
    sha256,
)


def vector(values: list[float] | np.ndarray) -> str:
    return "{" + ", ".join(cpp_float(float(value)) for value in values) + "}"


def validate_opaque(shape: dict[str, Any], label: str) -> None:
    if not shape.get("depth_test") or not shape.get("depth_write"):
        raise ValueError(f"interior opaque pass requires depth test/write: {label}")
    if int(shape.get("depth_function", -1)) != 3:
        raise ValueError(f"interior opaque pass requires NIF LEQUAL depth state: {label}")
    if int(shape.get("texture_apply_mode", -1)) != 2:
        raise ValueError(f"interior opaque pass requires texture apply mode 2: {label}")
    if bool(shape["alpha_test"]) or int(shape["alpha_threshold"]) != 0:
        raise ValueError(f"interior opaque pass excludes alpha-tested shapes: {label}")
    if not math.isclose(float(shape["material"]["alpha"]), 1.0, abs_tol=1e-6):
        raise ValueError(f"interior opaque pass requires material alpha 1: {label}")


def rotation_matrix(rotation_degrees: list[float]) -> np.ndarray:
    """Match Misc::Convert::makeOsgQuat: Rz(-z) * Ry(-y) * Rx(-x)."""
    x, y, z = (-math.radians(float(value)) for value in rotation_degrees)
    rx = np.asarray(
        [[1.0, 0.0, 0.0], [0.0, math.cos(x), -math.sin(x)], [0.0, math.sin(x), math.cos(x)]],
        dtype=np.float64,
    )
    ry = np.asarray(
        [[math.cos(y), 0.0, math.sin(y)], [0.0, 1.0, 0.0], [-math.sin(y), 0.0, math.cos(y)]],
        dtype=np.float64,
    )
    rz = np.asarray(
        [[math.cos(z), -math.sin(z), 0.0], [math.sin(z), math.cos(z), 0.0], [0.0, 0.0, 1.0]],
        dtype=np.float64,
    )
    return rz @ ry @ rx


def load_documents(scene_path: Path, scene: dict[str, Any]) -> dict[str, dict[str, Any]]:
    documents: dict[str, dict[str, Any]] = {}
    for name, model in scene["models"].items():
        export_path = (scene_path.parent / model["export"]).resolve()
        source_path = (scene_path.parent / model["source"]).resolve()
        document = json.loads(export_path.read_text(encoding="utf-8"))
        if document.get("schema") != 1:
            raise ValueError(f"unsupported NIF export schema for model {name}")
        documents[name] = {
            "document": document,
            "export_path": export_path,
            "source_path": source_path,
            "source_sha256": sha256(source_path),
        }
    return documents


def load_scene_textures(
    documents: dict[str, dict[str, Any]], root: Path
) -> tuple[list[Texture], dict[str, int]]:
    textures: list[Texture] = []
    lookup: dict[str, int] = {}
    folded: dict[str, int] = {}
    pixel_cursor = 0
    for model in documents.values():
        for shape in model["document"]["shapes"]:
            if not shape["renderable"]:
                continue
            candidate = str(shape["texture_candidate"])
            key = candidate.casefold()
            if key in folded:
                lookup[candidate] = folded[key]
                continue
            path = resolve_texture(root, candidate)
            rgba = np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)
            if rgba.ndim != 3 or rgba.shape[2] != 4:
                raise ValueError(f"texture did not decode as RGBA: {path}")
            pixel_cursor = (pixel_cursor + 31) & ~31
            index = len(textures)
            folded[key] = index
            lookup[candidate] = index
            textures.append(Texture(candidate, path, rgba, pixel_cursor))
            pixel_cursor += int(rgba.shape[0] * rgba.shape[1])
    return textures, lookup


def material_key(shape: dict[str, Any]) -> int:
    state = {
        "material": shape["material"],
        "depth_compare": "less_equal",
        "alpha_test": False,
        "alpha_threshold": 0,
    }
    return fnv1a64(json.dumps(state, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def build_scene_arrays(
    scene: dict[str, Any],
    documents: dict[str, dict[str, Any]],
    texture_lookup: dict[str, int],
    shader_permutation: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[list[float]], list[int], dict[str, int]]:
    shapes: list[dict[str, Any]] = []
    batches: list[dict[str, Any]] = []
    vertices: list[list[float]] = []
    indices: list[int] = []
    totals = {"source_shapes": 0, "rendered_shapes": 0, "excluded_shapes": 0}
    program_key = fnv1a64(shader_permutation.encode("ascii"))
    shared_material_key: int | None = None

    for instance_index, instance in enumerate(scene["instances"]):
        model = documents[instance["model"]]
        document = model["document"]
        transform = rotation_matrix(instance.get("rotation_degrees", [0.0, 0.0, 0.0]))
        translation = np.asarray(instance["position"], dtype=np.float64)
        scale = float(instance.get("scale", 1.0))
        if not math.isfinite(scale) or scale <= 0.0:
            raise ValueError(f"invalid scale for instance {instance['id']}")

        totals["source_shapes"] += int(document["summary"]["source_shapes"])
        totals["rendered_shapes"] += int(document["summary"]["rendered_shapes"])
        totals["excluded_shapes"] += int(document["summary"]["excluded_shapes"])
        for source_index, source_shape in enumerate(document["shapes"]):
            if not source_shape["renderable"]:
                continue
            label = f"{instance['id']}:{source_shape.get('name', source_index)}"
            validate_opaque(source_shape, label)
            key = material_key(source_shape)
            if shared_material_key is None:
                shared_material_key = key
            if key != shared_material_key:
                # The RPCS3 world-shader path currently retains valid color for
                # only the first physical batch. Preserve the source leaf in the
                # source/exclusion accounting and fail closed instead of silently
                # drawing it with a different resolved material.
                totals["rendered_shapes"] -= 1
                totals["excluded_shapes"] += 1
                continue
            first_vertex = len(vertices)
            first_index = len(indices)
            for triangle in source_shape["triangles"]:
                for source_vertex_index in triangle:
                    if not 0 <= int(source_vertex_index) < len(source_shape["vertices"]):
                        raise ValueError(f"triangle index exceeds shape vertex count: {label}")
                    source_vertex_index = int(source_vertex_index)
                    position = np.asarray(source_shape["vertices"][source_vertex_index], dtype=np.float64)
                    normal = np.asarray(source_shape["normals"][source_vertex_index], dtype=np.float64)
                    world_position = transform @ (position * scale) + translation
                    world_normal = normalize(transform @ normal)
                    uv = source_shape["uvs"][source_vertex_index]
                    color = source_shape["colors"][source_vertex_index]
                    vertices.append(
                        [
                            *[float(value) for value in world_position],
                            1.0,
                            *[float(value) for value in world_normal],
                            float(uv[0]),
                            float(uv[1]),
                            *[float(value) for value in color],
                        ]
                    )
                    if len(vertices) > 0x10000:
                        raise ValueError("interior fixture exceeds 16-bit diagnostic index space")
                    indices.append(len(vertices) - 1)

            count = len(indices) - first_index
            if count == 0 or count % 3 != 0:
                raise ValueError(f"shape has no complete triangles: {label}")
            texture_index = texture_lookup[source_shape["texture_candidate"]]
            mesh_key = fnv1a64(
                f"{instance_index}:{instance['id']}:{instance['model']}:{source_index}:{count}".encode("utf-8")
            )
            shape = {
                "first_vertex": first_vertex,
                "vertex_count": count,
                "first_index": first_index,
                "index_count": count,
                "texture_index": texture_index,
                "alpha_test": False,
                "alpha_threshold": 0,
                "depth_compare": 1,
                "material": source_shape["material"],
                "pass_key": fnv1a64(b"opaque_world"),
                "program_key": program_key,
                "material_key": key,
                "mesh_key": mesh_key,
                "label": label,
            }
            shapes.append(shape)

            if (
                batches
                and batches[-1]["material_key"] == key
                and batches[-1]["texture_index"] == texture_index
                and batches[-1]["first_vertex"] + batches[-1]["vertex_count"] == first_vertex
            ):
                batches[-1]["vertex_count"] += count
                batches[-1]["index_count"] += count
            else:
                batches.append(
                    {
                        "first_vertex": first_vertex,
                        "vertex_count": count,
                        "first_index": first_index,
                        "index_count": count,
                        "texture_index": texture_index,
                        "indexed": False,
                        "material": source_shape["material"],
                        "material_key": key,
                    }
                )
    if not shapes or not batches:
        raise ValueError("no opaque interior shapes reached the fixture")
    return shapes, batches, vertices, indices, totals


def clip_polygon(
    polygon: list[list[float]], component: int, boundary: float, keep_greater: bool
) -> list[list[float]]:
    if not polygon:
        return []

    def inside(vertex: list[float]) -> bool:
        return vertex[component] >= boundary - 1e-9 if keep_greater else vertex[component] <= boundary + 1e-9

    result: list[list[float]] = []
    previous = polygon[-1]
    previous_inside = inside(previous)
    for current in polygon:
        current_inside = inside(current)
        if current_inside != previous_inside:
            denominator = current[component] - previous[component]
            if abs(denominator) > 1e-12:
                amount = (boundary - previous[component]) / denominator
                result.append(
                    [left + (right - left) * amount for left, right in zip(previous, current, strict=True)]
                )
        if current_inside:
            result.append(current)
        previous = current
        previous_inside = current_inside
    return result


def build_repeat_atlas(
    shapes: list[dict[str, Any]],
    vertices: list[list[float]],
    textures: list[Texture],
    maximum_width: int = 1024,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[list[float]], list[int], Texture, list[dict[str, int]]]:
    placements: list[dict[str, int]] = []
    used_texture_indices = list(dict.fromkeys(shape["texture_index"] for shape in shapes))
    cursor_x = 0
    cursor_y = 0
    shelf_height = 0
    used_width = 0
    for source_index in used_texture_indices:
        texture = textures[source_index]
        packed_width = texture.width + 2
        packed_height = texture.height + 2
        if packed_width > maximum_width:
            raise ValueError(f"texture is wider than the interior atlas: {texture.candidate}")
        if cursor_x and cursor_x + packed_width > maximum_width:
            cursor_y += shelf_height
            cursor_x = 0
            shelf_height = 0
        placements.append(
            {
                "source_index": source_index,
                "x": cursor_x,
                "y": cursor_y,
                "width": packed_width,
                "height": packed_height,
            }
        )
        cursor_x += packed_width
        used_width = max(used_width, cursor_x)
        shelf_height = max(shelf_height, packed_height)
    atlas_width = (used_width + 15) & ~15
    atlas_height = cursor_y + shelf_height
    if atlas_width > 4096 or atlas_height > 4096:
        raise ValueError("interior atlas exceeds the RSX 4096x4096 texture limit")
    atlas_rgba = np.zeros((atlas_height, atlas_width, 4), dtype=np.uint8)
    for placement in placements:
        texture = textures[placement["source_index"]]
        x = placement["x"] + 1
        y = placement["y"] + 1
        width = texture.width
        height = texture.height
        atlas_rgba[y : y + height, x : x + width] = texture.rgba
        atlas_rgba[y - 1, x : x + width] = texture.rgba[-1]
        atlas_rgba[y + height, x : x + width] = texture.rgba[0]
        atlas_rgba[y : y + height, x - 1] = texture.rgba[:, -1]
        atlas_rgba[y : y + height, x + width] = texture.rgba[:, 0]
        atlas_rgba[y - 1, x - 1] = texture.rgba[-1, -1]
        atlas_rgba[y - 1, x + width] = texture.rgba[-1, 0]
        atlas_rgba[y + height, x - 1] = texture.rgba[0, -1]
        atlas_rgba[y + height, x + width] = texture.rgba[0, 0]

    atlas_shapes: list[dict[str, Any]] = []
    atlas_vertices: list[list[float]] = []
    atlas_indices: list[int] = []
    placement_lookup = {placement["source_index"]: placement for placement in placements}
    for shape in shapes:
        source_texture = textures[shape["texture_index"]]
        placement = placement_lookup[shape["texture_index"]]
        first_vertex = len(atlas_vertices)
        for triangle_offset in range(shape["first_vertex"], shape["first_vertex"] + shape["vertex_count"], 3):
            triangle = [list(vertex) for vertex in vertices[triangle_offset : triangle_offset + 3]]
            min_u = min(vertex[7] for vertex in triangle)
            max_u = max(vertex[7] for vertex in triangle)
            min_v = min(vertex[8] for vertex in triangle)
            max_v = max(vertex[8] for vertex in triangle)
            tile_min_u = math.floor(min_u + 1e-8)
            tile_max_u = math.ceil(max_u - 1e-8) - 1
            tile_min_v = math.floor(min_v + 1e-8)
            tile_max_v = math.ceil(max_v - 1e-8) - 1
            for tile_v in range(tile_min_v, tile_max_v + 1):
                for tile_u in range(tile_min_u, tile_max_u + 1):
                    polygon = triangle
                    polygon = clip_polygon(polygon, 7, float(tile_u), True)
                    polygon = clip_polygon(polygon, 7, float(tile_u + 1), False)
                    polygon = clip_polygon(polygon, 8, float(tile_v), True)
                    polygon = clip_polygon(polygon, 8, float(tile_v + 1), False)
                    if len(polygon) < 3:
                        continue
                    for fan_index in range(1, len(polygon) - 1):
                        for source_vertex in (polygon[0], polygon[fan_index], polygon[fan_index + 1]):
                            vertex = list(source_vertex)
                            normal = normalize(np.asarray(vertex[4:7], dtype=np.float64))
                            vertex[4:7] = [float(value) for value in normal]
                            local_u = min(1.0, max(0.0, vertex[7] - tile_u))
                            local_v = min(1.0, max(0.0, vertex[8] - tile_v))
                            vertex[7] = (
                                placement["x"] + 1 + local_u * source_texture.width
                            ) / atlas_width
                            vertex[8] = (
                                placement["y"] + 1 + local_v * source_texture.height
                            ) / atlas_height
                            atlas_vertices.append(vertex)
                            if len(atlas_vertices) > 0x10000:
                                raise ValueError("repeat-safe atlas fixture exceeds 16-bit index space")
                            atlas_indices.append(len(atlas_vertices) - 1)
        count = len(atlas_vertices) - first_vertex
        if count == 0 or count % 3 != 0:
            raise ValueError(f"atlas subdivision removed shape {shape['label']}")
        atlas_shape = dict(shape)
        atlas_shape.update(
            {
                "first_vertex": first_vertex,
                "vertex_count": count,
                "first_index": first_vertex,
                "index_count": count,
                "texture_index": 0,
            }
        )
        atlas_shapes.append(atlas_shape)

    first = atlas_shapes[0]
    if any(shape["material_key"] != first["material_key"] for shape in atlas_shapes[1:]):
        raise ValueError("single interior atlas requires one resolved material")
    batches = [
        {
            "first_vertex": 0,
            "vertex_count": len(atlas_vertices),
            "first_index": 0,
            "index_count": len(atlas_indices),
            "texture_index": 0,
            "indexed": False,
            "material": first["material"],
            "material_key": first["material_key"],
        }
    ]
    atlas = Texture("__wp130b_repeat_atlas__", Path(), atlas_rgba, 0)
    return atlas_shapes, batches, atlas_vertices, atlas_indices, atlas, placements


def write_header(
    output: Path,
    composite_source_sha: str,
    shader_permutation: str,
    scene: dict[str, Any],
    totals: dict[str, int],
    shapes: list[dict[str, Any]],
    batches: list[dict[str, Any]],
    vertices: list[list[float]],
    indices: list[int],
    textures: list[Texture],
    pixels: list[int],
    content_hash: str,
) -> None:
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
        lines.append(
            f"    {{{vector(vertex[0:4])}, {vector(vertex[4:7])}, {vector(vertex[7:9])}, {vector(vertex[9:13])}}},"
        )
    lines.extend(["}};", f"inline constexpr std::array<std::uint16_t, {len(indices)}> Indices = {{{{"])
    for cursor in range(0, len(indices), 24):
        lines.append("    " + ", ".join(str(value) for value in indices[cursor : cursor + 24]) + ",")
    lines.extend(["}};", f"inline constexpr std::array<NifSceneTexture, {len(textures)}> Textures = {{{{"])
    for texture in textures:
        lines.append(f"    {{{texture.width}, {texture.height}, {texture.pixel_offset}, {texture.width * 4}}},")
    lines.extend(["}};", f"inline constexpr std::array<std::uint32_t, {len(pixels)}> TexturePixels = {{{{"])
    for cursor in range(0, len(pixels), 12):
        lines.append("    " + ", ".join(f"0x{value:08x}U" for value in pixels[cursor : cursor + 12]) + ",")
    lines.extend(["}};", f"inline constexpr std::array<NifSceneShape, {len(shapes)}> Shapes = {{{{"])
    for shape in shapes:
        material = shape["material"]
        lines.append(
            "    {"
            f"{shape['first_vertex']}, {shape['vertex_count']}, {shape['first_index']}, {shape['index_count']}, "
            f"{shape['texture_index']}, 0, false, 1, "
            f"{vector([*material['ambient'], material['alpha']])}, "
            f"{vector([*material['diffuse'], material['alpha']])}, "
            f"{vector(material['emissive'])}, {vector([*material['specular'], 1.0])}, "
            f"{cpp_float(float(material['shininess']))}, {cpp_u64(shape['pass_key'])}, "
            f"{cpp_u64(shape['program_key'])}, {cpp_u64(shape['material_key'])}, {cpp_u64(shape['mesh_key'])}"
            "},"
        )
    lines.extend(["}};", f"inline constexpr std::array<NifSceneBatch, {len(batches)}> Batches = {{{{"])
    for batch in batches:
        material = batch["material"]
        lines.append(
            "    {"
            f"{batch['first_vertex']}, {batch['vertex_count']}, {batch['first_index']}, {batch['index_count']}, "
            f"{batch['texture_index']}, false, "
            f"{vector([*material['ambient'], material['alpha']])}, "
            f"{vector([*material['diffuse'], material['alpha']])}, "
            f"{vector(material['emissive'])}, {vector([*material['specular'], 1.0])}, "
            f"{cpp_float(float(material['shininess']))}, {cpp_u64(batch['material_key'])}"
            "},"
        )

    sun = scene.get("sun", {"direction": [0.0, 0.0, 1.0], "diffuse": [0.0, 0.0, 0.0]})
    lights = [
        {
            "position": [*sun["direction"], 0.0],
            "ambient": [0.0, 0.0, 0.0, 0.0],
            "diffuse": [*sun["diffuse"], 1.0],
            "specular": [0.0, 0.0, 0.0, 0.0],
            "attenuation": [1.0, 0.0, 0.0, 1000.0],
        },
        *scene["lights"],
    ]
    if len(lights) > 8:
        raise ValueError("world_lit fixture supports at most seven point lights plus the sun slot")
    lines.extend(["}};", f"inline constexpr std::array<NifSceneLight, {len(lights)}> Lights = {{{{"])
    for light in lights:
        lines.append(
            f"    {{{vector(light['position'])}, {vector(light['ambient'])}, {vector(light['diffuse'])}, "
            f"{vector(light['specular'])}, {vector(light['attenuation'])}}},"
        )
    view = scene["view"]
    lines.extend(
        [
            "}};",
            "inline constexpr NifSceneEnvironment Scene = {",
            f"    {vector(view['eye'])}, {vector(view['target'])},",
            f"    {vector(scene['ambient'])}, {vector(scene['fog_color'])},",
            f"    {cpp_float(float(view['field_of_view_degrees']))}, "
            f"{cpp_float(float(view['near_plane']))}, {cpp_float(float(view['far_plane']))}",
            "};",
            "inline constexpr NifSceneFixtureSummary Summary = {",
            f'    "{composite_source_sha}",',
            f'    "{shader_permutation}",',
            f"    {totals['source_shapes']}, {totals['rendered_shapes']}, {totals['excluded_shapes']},",
            f"    {len(vertices)}, {len(indices)}, {len(textures)}, {len(batches)}, {len(scene['instances'])}, {len(pixels)},",
            f"    {len(vertices) * 52}, {len(indices) * 2}, {len(pixels) * 4}, {cpp_u64(int(content_hash[:16], 16))}",
            "};",
            "}",
            "",
        ]
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def render_reference(
    output: Path,
    scene: dict[str, Any],
    shapes: list[dict[str, Any]],
    vertices: list[list[float]],
    indices: list[int],
    textures: list[Texture],
    width: int = 640,
    height: int = 360,
) -> None:
    view = scene["view"]
    camera = np.asarray(view["eye"], dtype=np.float64)
    target = np.asarray(view["target"], dtype=np.float64)
    forward = normalize(target - camera)
    right = normalize(np.cross(forward, np.asarray([0.0, 0.0, 1.0])))
    up = normalize(np.cross(right, forward))
    f = 1.0 / math.tan(math.radians(float(view["field_of_view_degrees"])) * 0.5)

    framebuffer = np.zeros((height, width, 3), dtype=np.float64)
    framebuffer[:, :, :] = np.asarray(scene["fog_color"][0:3], dtype=np.float64)
    depth = np.full((height, width), np.inf, dtype=np.float64)
    global_ambient = np.asarray(scene["ambient"][0:3], dtype=np.float64)
    point_lights = scene["lights"]

    for shape in shapes:
        texture = textures[shape["texture_index"]].rgba
        material = shape["material"]
        for offset in range(shape["first_index"], shape["first_index"] + shape["index_count"], 3):
            source = [vertices[index] for index in indices[offset : offset + 3]]
            world = np.asarray([vertex[0:3] for vertex in source], dtype=np.float64)
            relative = world - camera
            view_x = relative @ right
            view_y = relative @ up
            view_z = relative @ forward
            if np.any(view_z <= float(view["near_plane"])):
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
            inside &= pixel_depth <= target_depth + 1e-7
            if not np.any(inside):
                continue
            perspective_weights = np.stack(
                [w0 / view_z[0], w1 / view_z[1], w2 / view_z[2]], axis=-1
            ) / inverse_z[:, :, None]
            uv = np.asarray([vertex[7:9] for vertex in source], dtype=np.float64)
            interpolated_uv = np.einsum("...i,ij->...j", perspective_weights, uv)
            texture_x = np.floor(np.mod(interpolated_uv[:, :, 0], 1.0) * texture.shape[1]).astype(int)
            texture_y = np.floor(np.mod(interpolated_uv[:, :, 1], 1.0) * texture.shape[0]).astype(int)
            texture_x = np.clip(texture_x, 0, texture.shape[1] - 1)
            texture_y = np.clip(texture_y, 0, texture.shape[0] - 1)
            texel = texture[texture_y, texture_x, :3].astype(np.float64) / 255.0

            # world_lit is deliberately vertex-lit on RSX. Compute the light
            # equation at triangle vertices, clamp it there, and then apply the
            # same perspective interpolation the rasterizer uses.
            normals = np.asarray([vertex[4:7] for vertex in source], dtype=np.float64)
            normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
            diffuse_lighting = np.zeros_like(world)
            for light in point_lights:
                delta = np.asarray(light["position"][0:3], dtype=np.float64) - world
                distance = np.linalg.norm(delta, axis=1)
                direction = delta / np.maximum(distance[:, None], 1e-9)
                coefficient = np.asarray(light["attenuation"], dtype=np.float64)
                denominator = coefficient[0] + coefficient[1] * distance + coefficient[2] * distance * distance
                radial = np.clip(2.0 - distance / max(coefficient[3], 0.0001), 0.0, 1.0)
                radial = radial * radial * (3.0 - 2.0 * radial)
                influence = radial / np.maximum(denominator, 0.0001)
                lambert = np.maximum(0.0, np.sum(normals * direction, axis=1))
                diffuse_lighting += (
                    np.asarray(light["diffuse"][0:3], dtype=np.float64)[None, :]
                    * (lambert * influence)[:, None]
                )

            ambient = np.asarray(material["ambient"], dtype=np.float64) * global_ambient
            diffuse = np.asarray(material["diffuse"], dtype=np.float64)
            vertex_colors = np.asarray([vertex[9:12] for vertex in source], dtype=np.float64)
            vertex_lighting = np.clip(
                ambient[None, :] + diffuse[None, :] * diffuse_lighting, 0.0, 1.0
            ) * vertex_colors
            lighting = np.einsum("...i,ij->...j", perspective_weights, vertex_lighting)
            color = texel * lighting
            target_color = framebuffer[min_y : max_y + 1, min_x : max_x + 1]
            target_color[inside] = color[inside]
            target_depth[inside] = pixel_depth[inside]

    image = Image.fromarray(np.clip(framebuffer * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB")
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("scene", type=Path)
    parser.add_argument("texture_root", type=Path)
    parser.add_argument("--shader-pack", type=Path, required=True)
    parser.add_argument("--output-header", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--reference-image", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    scene_path = args.scene.resolve()
    scene = json.loads(scene_path.read_text(encoding="utf-8"))
    if scene.get("schema") != 1:
        raise ValueError("unsupported interior scene schema")
    documents = load_documents(scene_path, scene)
    shader_pack = json.loads(args.shader_pack.read_text(encoding="utf-8"))
    world = next(program for program in shader_pack["programs"] if program["name"] == "world_lit")
    if len(world["openmw_permutations"]) != 1:
        raise ValueError("world_lit must have exactly one certified permutation")
    shader_permutation = world["openmw_permutations"][0]
    source_textures, texture_lookup = load_scene_textures(documents, args.texture_root)
    shapes, batches, vertices, indices, totals = build_scene_arrays(
        scene, documents, texture_lookup, shader_permutation
    )
    shapes, batches, vertices, indices, atlas, atlas_placements = build_repeat_atlas(
        shapes, vertices, source_textures
    )
    textures = [atlas]
    geometry_hash = hash_geometry(vertices, indices)
    pixels = argb_pixels(textures)
    source_digest = hashlib.sha256()
    source_digest.update(scene_path.read_bytes())
    for name in sorted(documents):
        source_digest.update(name.encode("utf-8"))
        source_digest.update(bytes.fromhex(documents[name]["source_sha256"]))
    composite_source_sha = source_digest.hexdigest()
    write_header(
        args.output_header,
        composite_source_sha,
        shader_permutation,
        scene,
        totals,
        shapes,
        batches,
        vertices,
        indices,
        textures,
        pixels,
        geometry_hash,
    )
    render_reference(args.reference_image, scene, shapes, vertices, indices, textures)
    manifest = {
        "schema": 1,
        "asset_policy": "cache_only_no_redistribution",
        "cell": scene["cell"],
        "source_sha256": composite_source_sha,
        "shader": {"name": "world_lit", "permutation_sha256": shader_permutation},
        "runtime_payload": {
            "instances": len(scene["instances"]),
            "source_shapes": totals["source_shapes"],
            "logical_records": len(shapes),
            "physical_batches": len(batches),
            "vertices": len(vertices),
            "indices": len(indices),
            "triangles": len(indices) // 3,
            "textures": len(textures),
            "lights": len(scene["lights"]),
            "vertex_bytes": len(vertices) * 52,
            "index_bytes": len(indices) * 2,
            "texture_bytes": len(pixels) * 4,
            "geometry_sha256": geometry_hash,
            "header_sha256": sha256(args.output_header),
            "atlas": {
                "width": atlas.width,
                "height": atlas.height,
                "rgba_sha256": hashlib.sha256(atlas.rgba.tobytes()).hexdigest(),
                "regions": [
                    {
                        "candidate": texture.candidate,
                        **placement,
                    }
                    for placement in atlas_placements
                    for texture in [source_textures[placement["source_index"]]]
                ],
            },
        },
        "models": {
            name: {
                "source_sha256": model["source_sha256"],
                "export_sha256": sha256(model["export_path"]),
                "summary": model["document"]["summary"],
            }
            for name, model in documents.items()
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
        "OPENMW_PS3_INTERIOR_FIXTURE "
        f"instances={len(scene['instances'])} records={len(shapes)} batches={len(batches)} "
        f"vertices={len(vertices)} triangles={len(indices) // 3} textures={len(textures)} "
        f"point_lights={len(scene['lights'])} "
        f"payload_bytes={len(vertices) * 52 + len(indices) * 2 + len(pixels) * 4}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
