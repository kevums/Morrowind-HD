#!/usr/bin/env python3
"""Generate a cache-only C++ fixture from the pinned desktop shader corpus."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


PROGRAM_IDS = {
    "63c115e4acca19179707ba74365b5e6527a36de690b85bf7660436da05f8ac3c": "UiTextured",
    "302333add533522554cef131bc88290f7f8a212b699748fb520563162ab3d783": "FullscreenCopy",
    "98760b9b321a7e24464e7ca23f0a236a55358a5dbfa55adec3c5d35252972a4e": "ShadowAlpha",
    "54d78f7d2f94ef9463448ef53e954a06b51c2684552aa15188997cb0d8890f9f": "WorldLit",
    "2aa0197fc8a0d5ed2e36a3dd38f437e30e39ab1a63102320258107bcf76830b5": "RippleBlobber",
    "f4f0be45175cc483f3b8e780e39dad9704cdf3d3d10cfaae95522a8f788f5cb2": "RippleSimulate",
}

STAGES = {
    "GL_VERTEX_SHADER": "osg::Shader::VERTEX",
    "GL_TESS_CONTROL_SHADER": "osg::Shader::TESSCONTROL",
    "GL_TESS_EVALUATION_SHADER": "osg::Shader::TESSEVALUATION",
    "GL_GEOMETRY_SHADER": "osg::Shader::GEOMETRY",
    "GL_FRAGMENT_SHADER": "osg::Shader::FRAGMENT",
    "GL_COMPUTE_SHADER": "osg::Shader::COMPUTE",
}


def byte_array(name: str, value: str) -> list[str]:
    encoded = value.encode("utf-8")
    lines = [f"inline constexpr unsigned char {name}[] = {{"]
    for offset in range(0, len(encoded), 24):
        chunk = ", ".join(str(byte) for byte in encoded[offset : offset + 24])
        lines.append(f"    {chunk},")
    lines.append("};")
    return lines


def generate(corpus_path: Path, output_path: Path) -> None:
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    shaders = {item["sha256"]: item for item in corpus["shaders"]}
    programs = {item["sha256"]: item for item in corpus["program_permutations"]}
    missing = PROGRAM_IDS.keys() - programs.keys()
    if missing:
        raise RuntimeError(f"selected permutations absent from corpus: {sorted(missing)}")

    used_hashes: list[str] = []
    for program_hash in PROGRAM_IDS:
        for attached in programs[program_hash]["attached_shaders"]:
            if attached["sha256"] not in used_hashes:
                used_hashes.append(attached["sha256"])
    shader_indices = {shader_hash: index for index, shader_hash in enumerate(used_hashes)}

    lines = [
        "#pragma once",
        "",
        "#include <array>",
        "#include <cstddef>",
        "#include <cstdint>",
        "",
        "#include <osg/Shader>",
        "",
        "#include \"ShaderPermutationCatalog.hpp\"",
        "",
        "namespace OpenMWPS3::TestFixture",
        "{",
        "    struct ShaderSource",
        "    {",
        "        osg::Shader::Type type;",
        "        const unsigned char* bytes;",
        "        std::size_t size;",
        "    };",
        "",
        "    struct Program",
        "    {",
        "        ShaderPack::ProgramId id;",
        "        const char* sha256;",
        "        std::array<std::uint16_t, 8> shaders;",
        "        std::uint32_t shaderCount;",
        "    };",
        "",
    ]
    for index, shader_hash in enumerate(used_hashes):
        lines.extend(f"    {line}" for line in byte_array(f"ShaderBytes{index}", shaders[shader_hash]["source"]))
        lines.append("")

    lines.extend(
        [
            f"    inline constexpr std::array<ShaderSource, {len(used_hashes)}> Shaders = {{ {{",
        ]
    )
    for index, shader_hash in enumerate(used_hashes):
        stage = shaders[shader_hash]["stage"]
        lines.append(f"        {{ {STAGES[stage]}, ShaderBytes{index}, sizeof(ShaderBytes{index}) }},")
    lines.extend(["    } };", "", f"    inline constexpr std::array<Program, {len(PROGRAM_IDS)}> Programs = {{ {{"])
    for program_hash, program_id in PROGRAM_IDS.items():
        indices = [shader_indices[item["sha256"]] for item in programs[program_hash]["attached_shaders"]]
        padded = indices + [0] * (8 - len(indices))
        lines.append(
            "        { ShaderPack::ProgramId::%s, \"%s\", { %s }, %d },"
            % (program_id, program_hash, ", ".join(str(index) for index in padded), len(indices))
        )
    lines.extend(["    } };", "}", ""])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    generate(arguments.corpus, arguments.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
