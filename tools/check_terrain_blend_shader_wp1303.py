#!/usr/bin/env python3
"""Compile the actual control/candidate shaders with the pinned PS3 Cg tools."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect(dump):
    instructions = [line.strip() for line in dump.splitlines()
                    if re.match(r"^\s*[A-Z][A-Z0-9]*(?:\s|;)", line)]
    control = [line for line in instructions
               if re.match(r"(?:BRA|ARL|CAL|RET|IF|ELSE|ENDIF|LOOP|REP|ENDLOOP|ENDREP)\b", line)]
    return {"control_flow": control,
            "relative_addressing": any(re.search(r"\[\s*A[0-9]", line) for line in instructions),
            "vertex_alpha_export": any(re.match(r"MOV\s+result\.color\.w,\s*vertex\.color(?:\.w)?;", line)
                                       for line in instructions),
            "blend_uv_export": any("result.texcoord[1]" in line for line in instructions),
            "reflection": re.findall(r"^#var\s+\S+\s+(\S+)\s+:\s+:\s+c\[", dump, re.M)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=Path("/home/kevums/.cache/openmw-ps3/wp932-rsx"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    cache = dict(re.findall(r"^([A-Za-z_][A-Za-z_0-9]*):[^=\r\n]+=([^\r\n]*)$",
                            (args.build / "CMakeCache.txt").read_text(), re.M))
    compiler = Path(cache["PS3DEV_ROOT"]) / "bin/cgcomp"
    library_dir = Path(cache["OPENMW_PS3_CG_LIBRARY_DIR"])
    lock = json.loads((root / "config/shader-toolchain-lock.json").read_text())
    if sha(compiler) != lock["cgcomp"]["sha256"] or sha(library_dir / "libCg.so") != lock["cg_runtime"]["sha256"]:
        raise RuntimeError("PS3 Cg toolchain identity drifted")
    output.mkdir(parents=True, exist_ok=False)
    relative = "platform/ps3/shader_pack/sources/terrain_blend.vcg"
    control_source = output / "control.vcg"
    control_source.write_bytes(subprocess.check_output(["git", "show", "09284d62:" + relative], cwd=root))
    candidate_source = output / "candidate.vcg"
    candidate_source.write_bytes((root / relative).read_bytes())
    env = {**os.environ, "LD_LIBRARY_PATH": str(library_dir)}
    data = {}
    for name, source in (("control", control_source), ("candidate", candidate_source)):
        binary = output / (name + ".vpo")
        run = subprocess.run([str(compiler), "-v", "-d", "-e", "main", str(source), str(binary)],
                             env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (output / (name + "-compile.log")).write_text(run.stdout)
        run.check_returncode()
        dump = Path(str(binary) + ".dump")
        data[name] = {**inspect(dump.read_text()), "source_sha256": sha(source),
                      "binary_sha256": sha(binary), "dump_sha256": sha(dump)}
    before, after = data["control"], data["candidate"]
    reflected = set(after["reflection"])
    checks = {
        "control_reproduces_bra_arl": any(line.startswith("BRA") for line in before["control_flow"])
            and any(line.startswith("ARL") for line in before["control_flow"]),
        "candidate_no_dynamic_control": not after["control_flow"] and not after["relative_addressing"],
        "vertex_alpha_export_retained": before["vertex_alpha_export"] and after["vertex_alpha_export"],
        "blend_uv_export_retained": before["blend_uv_export"] and after["blend_uv_export"],
        "all_primary_light_slots_reflected": all(f"{kind}[{i}]" in reflected
            for kind in ("lightPosition", "lightDiffuse") for i in range(8))
            and all(f"{kind}[{i}]" in reflected
                    for kind in ("lightAmbient", "lightAttenuation") for i in range(1, 8)),
        "only_directional_specular_reflected": "lightSpecular[0]" in reflected
            and all(f"lightSpecular[{i}]" not in reflected for i in range(1, 8)),
        "matrices_and_materials_reflected": set(("modelViewProjection", "modelView", "textureMatrix",
            "blendTextureMatrix", "pointLightCount", "globalAmbient", "materialEmission",
            "materialSpecular", "materialShininess")).issubset(reflected),
        "fragment_source_unchanged": sha(root / "platform/ps3/shader_pack/sources/terrain_blend.fcg")
            == "fabfdc94822565b627c27aed601a35ffa26dacb9584343d19d17a63736b4b010",
    }
    result = {"schema_version": 1, "work_package": "WP-1303", "checks": checks,
              "passed": all(checks.values()), "shaders": data,
              "cgcomp_sha256": sha(compiler), "libcg_sha256": sha(library_dir / "libCg.so"),
              "runtime_correctness_validated": False}
    (output / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"passed": result["passed"], "checks": checks}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
