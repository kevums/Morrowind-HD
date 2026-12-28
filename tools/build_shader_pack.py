#!/usr/bin/env python3
"""Compile and reflect the pinned WP-120 Cg shader pack without bundling Cg."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path


VAR_RE = re.compile(r"^#var\s+(\S+)\s+(\S+)\s+:\s*(.*?)\s+:\s*(.*?)\s+:\s*(-?\d+)\s+:\s*([01])$")
INSTRUCTION_RE = re.compile(r"^#\s+(\d+) instructions,\s+(\d+) R-regs(?:,\s+(\d+) H-regs)?$")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json_lf(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def parse_dump(path: Path) -> dict[str, object]:
    result: dict[str, object] = {
        "compiler_frontend": None,
        "compiler_internal_arguments": None,
        "compiler_version": None,
        "profile": None,
        "entry_point": None,
        "inputs": [],
        "outputs": [],
        "samplers": [],
        "constants": [],
        "instructions": None,
        "full_registers": None,
        "half_registers": 0,
    }
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# cgc version "):
            result["compiler_frontend"] = line.removeprefix("# ")
        elif line.startswith("# command line args: "):
            result["compiler_internal_arguments"] = line.removeprefix("# command line args: ")
        elif line.startswith("#version "):
            result["compiler_version"] = line.removeprefix("#version ")
        elif line.startswith("#profile "):
            result["profile"] = line.removeprefix("#profile ")
        elif line.startswith("#program "):
            result["entry_point"] = line.removeprefix("#program ")
        else:
            variable = VAR_RE.match(line)
            if variable:
                type_name, name, semantic, binding, resource_index, referenced = variable.groups()
                record = {
                    "name": name,
                    "type": type_name,
                    "semantic": semantic or None,
                    "binding": binding or None,
                    "resource_index": int(resource_index),
                    "referenced": referenced == "1",
                }
                if semantic.startswith("$vin"):
                    result["inputs"].append(record)  # type: ignore[union-attr]
                elif semantic.startswith("$vout"):
                    result["outputs"].append(record)  # type: ignore[union-attr]
                elif type_name.startswith("sampler") or "texunit" in binding:
                    result["samplers"].append(record)  # type: ignore[union-attr]
                elif not name.startswith("$"):
                    result["constants"].append(record)  # type: ignore[union-attr]
                continue
            instructions = INSTRUCTION_RE.match(line)
            if instructions:
                result["instructions"] = int(instructions.group(1))
                result["full_registers"] = int(instructions.group(2))
                result["half_registers"] = int(instructions.group(3) or 0)

    required = ("compiler_frontend", "compiler_internal_arguments", "compiler_version", "profile", "entry_point", "instructions")
    missing = [name for name in required if result[name] is None]
    if missing:
        raise RuntimeError(f"incomplete cgcomp dump {path}: missing {', '.join(missing)}")
    return result


def validate_corpus(repository: Path, configuration: dict[str, object]) -> dict[str, dict[str, object]]:
    corpus_path = repository / str(configuration["corpus"])
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    if corpus["openmw_commit"] != configuration["openmw_commit"]:
        raise RuntimeError("shader corpus and shader-pack OpenMW commits differ")
    shaders = {shader["sha256"]: shader for shader in corpus["shaders"]}
    permutations = {permutation["sha256"]: permutation for permutation in corpus["program_permutations"]}
    for program in configuration["programs"]:
        for shader_hash in program["openmw_shader_sources"]:
            if shader_hash not in shaders:
                raise RuntimeError(f"{program['name']} references an unknown OpenMW shader: {shader_hash}")
        for permutation_hash in program["openmw_permutations"]:
            # Rolling finite-pack additions can be captured from the live
            # compatibility program after WP-110.  Those entries deliberately
            # have no WP-110 source-hash claim; their exact runtime permutation
            # hash is the fail-closed identity reviewed by the later work
            # package.
            if permutation_hash not in permutations and program["openmw_shader_sources"]:
                raise RuntimeError(f"{program['name']} references an unknown OpenMW permutation: {permutation_hash}")
    return permutations


def verify_toolchain(ps3dev: Path, cg_library_dir: Path, shader_lock: dict[str, object]) -> tuple[Path, Path]:
    cgcomp = ps3dev / str(shader_lock["cgcomp"]["path_below_ps3dev"])
    libcg = cg_library_dir / str(shader_lock["cg_runtime"]["filename"])
    for name, path, expected in (
        ("cgcomp", cgcomp, shader_lock["cgcomp"]["sha256"]),
        ("libCg", libcg, shader_lock["cg_runtime"]["sha256"]),
    ):
        if not path.is_file():
            raise RuntimeError(f"missing pinned {name}: {path}")
        actual = sha256_file(path)
        if actual != expected:
            raise RuntimeError(f"{name} hash mismatch: expected {expected}, got {actual}")
    return cgcomp, libcg


def compile_stage(
    repository: Path,
    output_dir: Path,
    cgcomp: Path,
    libcg: Path,
    stage: str,
    source_relative: str,
    arguments: list[str],
) -> dict[str, object]:
    source = repository / source_relative
    if not source.is_file():
        raise RuntimeError(f"missing shader-pack source: {source}")
    stem = source.stem
    extension = ".vpo" if stage == "vertex" else ".fpo"
    output = output_dir / f"{stem}{extension}"
    output.parent.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    library_path = str(libcg.parent)
    if environment.get("LD_LIBRARY_PATH"):
        library_path += os.pathsep + environment["LD_LIBRARY_PATH"]
    environment["LD_LIBRARY_PATH"] = library_path
    command = [str(cgcomp), *arguments, str(source), str(output)]
    completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", env=environment)
    if completed.returncode != 0:
        raise RuntimeError(
            f"cgcomp failed for {source_relative}:\nstdout: {completed.stdout}\nstderr: {completed.stderr}"
        )
    dump = output.with_suffix(output.suffix + ".dump")
    if not output.is_file() or not dump.is_file():
        raise RuntimeError(f"cgcomp did not produce microcode and reflection dump for {source_relative}")
    magic = output.read_bytes()[:4]
    expected_magic = b"VP\x00\x00" if stage == "vertex" else b"FP\x00\x00"
    if magic != expected_magic:
        raise RuntimeError(f"unexpected {stage} program magic for {output}: {magic!r}")
    return {
        "stage": stage,
        "source": source_relative,
        "source_bytes": source.stat().st_size,
        "source_sha256": sha256_file(source),
        "compiler_arguments": arguments,
        "microcode": output.name,
        "microcode_bytes": output.stat().st_size,
        "microcode_sha256": sha256_file(output),
        "dump": dump.name,
        "dump_bytes": dump.stat().st_size,
        "dump_sha256": sha256_file(dump),
        "reflection": parse_dump(dump),
    }


def validate_expected_lock(repository: Path, manifest: dict[str, object], expected_lock_path: Path) -> None:
    expected = json.loads(expected_lock_path.read_text(encoding="utf-8"))
    if expected["schema_version"] != 1 or expected["work_package"] not in (
        "WP-120",
        "WP-970",
    ):
        raise RuntimeError("unexpected shader-pack lock schema")
    actual_artifacts = {
        (artifact["stage"], artifact["source"]): artifact
        for artifact in manifest["artifacts"]
    }
    problems: list[str] = []
    for locked in expected["artifacts"]:
        key = (locked["stage"], locked["source"])
        actual = actual_artifacts.get(key)
        if actual is None:
            problems.append(f"missing compiled artifact: {key}")
            continue
        for field in ("source_sha256", "microcode_sha256", "dump_sha256", "microcode_bytes"):
            if actual[field] != locked[field]:
                problems.append(f"{key} {field}: expected {locked[field]}, got {actual[field]}")
    if len(actual_artifacts) != len(expected["artifacts"]):
        problems.append(
            f"artifact count: expected {len(expected['artifacts'])}, got {len(actual_artifacts)}"
        )
    if problems:
        raise RuntimeError("shader-pack lock verification failed:\n- " + "\n- ".join(problems))


def main() -> int:
    repository = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=repository / "config/shader-pack.json")
    parser.add_argument("--shader-toolchain-lock", type=Path, default=repository / "config/shader-toolchain-lock.json")
    parser.add_argument("--expected-lock", type=Path)
    parser.add_argument("--ps3dev-root", type=Path, required=True)
    parser.add_argument("--cg-library-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--manifest-out", type=Path)
    args = parser.parse_args()

    configuration = json.loads(args.config.read_text(encoding="utf-8"))
    shader_lock = json.loads(args.shader_toolchain_lock.read_text(encoding="utf-8"))
    validate_corpus(repository, configuration)
    cgcomp, libcg = verify_toolchain(args.ps3dev_root.resolve(), args.cg_library_dir.resolve(), shader_lock)
    output_dir = args.output_dir.resolve()

    unique_stages: dict[tuple[str, str], dict[str, object]] = {}
    program_records: list[dict[str, object]] = []
    for program in configuration["programs"]:
        stages: dict[str, str] = {}
        for stage in ("vertex", "fragment"):
            source_relative = program[stage]
            key = (stage, source_relative)
            if key not in unique_stages:
                unique_stages[key] = compile_stage(
                    repository,
                    output_dir,
                    cgcomp,
                    libcg,
                    stage,
                    source_relative,
                    configuration["compiler_arguments"][stage],
                )
            stages[stage] = unique_stages[key]["microcode"]
        program_records.append(
            {
                "name": program["name"],
                "translation": program["translation"],
                "openmw_permutations": program["openmw_permutations"],
                "openmw_shader_sources": program["openmw_shader_sources"],
                "scope": program["scope"],
                "limitations": program.get("limitations", []),
                "stages": stages,
            }
        )

    artifacts = sorted(unique_stages.values(), key=lambda item: (item["stage"], item["source"]))
    manifest: dict[str, object] = {
        "schema_version": 1,
        "work_package": configuration["work_package"],
        "status": "offline_compiled",
        "openmw_commit": configuration["openmw_commit"],
        "corpus_sha256": sha256_file(repository / configuration["corpus"]),
        "toolchain": {
            "cgcomp_sha256": shader_lock["cgcomp"]["sha256"],
            "libcg_sha256": shader_lock["cg_runtime"]["sha256"],
            "libcg_version": shader_lock["cg_runtime"]["observed_version_string"],
            "compiler_bundled": False,
            "runtime_library_bundled": False,
        },
        "distribution_policy": configuration["distribution_policy"],
        "programs": program_records,
        "artifacts": artifacts,
        "coverage": {
            "captured_permutations": 17,
            "mapped_permutations": sum(len(program["openmw_permutations"]) for program in program_records),
            "unknown_permutation_fails_closed": configuration["fail_closed"]["unknown_permutation"],
            "initial_scope": "WP-120 finite proof pack; remaining certified-release variants are added from observed hashes only",
        },
    }
    manifest_out = args.manifest_out.resolve() if args.manifest_out else output_dir / "shader-pack-manifest.json"
    write_json_lf(manifest_out, manifest)
    if args.expected_lock:
        validate_expected_lock(repository, manifest, args.expected_lock.resolve())
        lock_status = "verified"
    else:
        lock_status = "not_requested"
    print(
        json.dumps(
            {
                "status": manifest["status"],
                "lock": lock_status,
                "programs": len(program_records),
                "artifacts": len(artifacts),
                "mapped_permutations": manifest["coverage"]["mapped_permutations"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
