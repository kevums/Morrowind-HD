#!/usr/bin/env python3
"""Reject tracked donor code/artifacts and enforce the WP-090 policy."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path, PurePosixPath


BLOCKED_PARTS = {"quake", "quake2", "q2ps3", "yquake2", "ref_rsx"}
BLOCKED_SUFFIXES = {".vcg", ".fcg", ".vpo", ".fpo", ".pak"}
ALLOWED_ROOTS = {
    PurePosixPath("reports/quake2-ps3"),
    PurePosixPath("reports/donors"),
}
ALLOWED_EXACT = {
    PurePosixPath("config/donor-policy.json"),
    PurePosixPath("platform/ps3/rsx/shaders/solid_color.fcg"),
    PurePosixPath("platform/ps3/rsx/shaders/solid_color.vcg"),
    PurePosixPath("platform/ps3/rsx/shaders/textured_lod.fcg"),
    PurePosixPath("platform/ps3/rsx/shaders/textured_lod.vcg"),
    # Independently authored OpenMW translations locked by WP-120. Keep this
    # explicit so arbitrary shader files cannot bypass the donor-artifact gate.
    PurePosixPath("platform/ps3/shader_pack/sources/fullscreen.vcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/fullscreen_copy.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/ripple_blobber.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/ripple_simulate.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/shadow_alpha.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/shadow_alpha.vcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/ui_textured.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/ui_textured.vcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/world_lit.fcg"),
    PurePosixPath("platform/ps3/shader_pack/sources/world_lit.vcg"),
    # Native OpenMW PS3 shader sources reviewed against the port's original
    # history. The commit next to each path is its introduction in that tree.
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_constant_color.fcg"),  # a7b65ce0
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_constant_green.fcg"),  # 0e61033f
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_constant_magenta.fcg"),  # de225c49
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_ambient_emission_vertex_color.vcg"),  # 3b65a0be
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_directional_diffuse_vertex_color.vcg"),  # 14f5297c
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_global_ambient_vertex_color.vcg"),  # c7472a6a
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_input_vertex_color.vcg"),  # 892a1461
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_material_ambient_vertex_color.vcg"),  # 12eaaf47
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_point_light_primary_vertex_color.vcg"),  # 0d178771
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_position_constant_color.vcg"),  # c44f6785
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_position_vertex_color.vcg"),  # c52fd982
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_secondary_vertex_color.vcg"),  # 05ccf8c3
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_shadow0_vertex_color.vcg"),  # 255453ad
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_shadow1_vertex_color.vcg"),  # f282b827
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_shadow2_vertex_color.vcg"),  # 53b394fd
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_signature_vertex_color.vcg"),  # 12579c92
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_view_position_vertex_color.vcg"),  # d5afaef0
    PurePosixPath("platform/ps3/rsx/shaders/diagnostic_world_view_shadows_vertex_color.vcg"),  # c3c05ccd
    PurePosixPath("platform/ps3/rsx/shaders/world_lit_branch_free_primary.vcg"),  # cfeebaa0
    PurePosixPath("platform/ps3/shader_pack/sources/diagnostic_cloud_final_output.fcg"),  # 54f1b583
    PurePosixPath("platform/ps3/shader_pack/sources/diagnostic_cloud_fragment_inputs.fcg"),  # 27384db2
    PurePosixPath("platform/ps3/shader_pack/sources/diagnostic_terrain_fixed_uv.fcg"),  # 5075a4c1
    PurePosixPath("platform/ps3/shader_pack/sources/diagnostic_terrain_interpolated_uv.fcg"),  # 5075a4c1
    PurePosixPath("platform/ps3/shader_pack/sources/diagnostic_wpos_depth.fcg"),  # 55525ddc
    PurePosixPath("platform/ps3/shader_pack/sources/diagnostic_wpos_depth_centered.fcg"),  # bfb998f8
    PurePosixPath("platform/ps3/shader_pack/sources/sky.fcg"),  # 65930f4e
    PurePosixPath("platform/ps3/shader_pack/sources/sky.vcg"),  # 65930f4e
    PurePosixPath("platform/ps3/shader_pack/sources/terrain_base.fcg"),  # 401d0307
    PurePosixPath("platform/ps3/shader_pack/sources/terrain_base.vcg"),  # 401d0307
    PurePosixPath("platform/ps3/shader_pack/sources/terrain_blend.fcg"),  # 1994b6c9
    PurePosixPath("platform/ps3/shader_pack/sources/terrain_blend.vcg"),  # 1994b6c9
    PurePosixPath("platform/ps3/shader_pack/sources/ui_textured_stereo_mrt.fcg"),  # 92a9ec0c
    PurePosixPath("tools/check_donor_imports.py"),
    PurePosixPath("tools/verify_donor_policy.py"),
}


def tracked_files(root: Path) -> list[PurePosixPath]:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True,
        stdout=subprocess.PIPE,
    )
    return [PurePosixPath(item.decode("utf-8")) for item in result.stdout.split(b"\0") if item]


def is_allowed(path: PurePosixPath) -> bool:
    if path in ALLOWED_EXACT:
        return True
    return any(root == path or root in path.parents for root in ALLOWED_ROOTS)


def main() -> int:
    parser = argparse.ArgumentParser()
    repository = Path(__file__).resolve().parents[1]
    parser.add_argument("--root", type=Path, default=repository)
    parser.add_argument("--policy", type=Path, default=repository / "config" / "donor-policy.json")
    args = parser.parse_args()

    policy = json.loads(args.policy.read_text(encoding="utf-8"))
    problems: list[str] = []
    if policy["policy"].get("literal_copy_allowed") is not False:
        problems.append("donor policy must keep literal_copy_allowed=false")
    for component in policy["components"]:
        if component["disposition"] == "attributed_copy":
            problems.append(f"attributed_copy is not authorized: {component['id']}")

    for relative in tracked_files(args.root.resolve()):
        if is_allowed(relative):
            continue
        folded_parts = {part.casefold() for part in relative.parts}
        suffix = relative.suffix.casefold()
        if folded_parts.intersection(BLOCKED_PARTS):
            problems.append(f"tracked donor-like path outside reports/policy: {relative}")
        if suffix in BLOCKED_SUFFIXES:
            problems.append(f"tracked donor shader/game artifact: {relative}")

    if problems:
        print("Donor import policy failed:")
        for problem in problems:
            print(f"- {problem}")
        return 1
    print("Donor import policy passed: no literal or attributed donor code is tracked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
