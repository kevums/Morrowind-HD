#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import subprocess
import unittest
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ShaderPackTest(unittest.TestCase):
    def test_sources_registry_lock_and_manifest_agree(self) -> None:
        configuration = json.loads((REPOSITORY / "config/shader-pack.json").read_text(encoding="utf-8"))
        lock = json.loads((REPOSITORY / "config/shader-pack-lock.json").read_text(encoding="utf-8"))
        manifest = json.loads((REPOSITORY / "reports/shaders/wp120-shader-pack.json").read_text(encoding="utf-8"))
        report_path = REPOSITORY / "reports/shaders/wp120-offline-pack.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        registry = "\n".join(
            path.read_text(encoding="utf-8")
            for path in (
                REPOSITORY / "platform/ps3/shader_pack/ShaderPermutationCatalog.hpp",
                REPOSITORY / "platform/ps3/shader_pack/ShaderPackRegistry.cpp",
            )
        )

        locked = {(item["stage"], item["source"]): item for item in lock["artifacts"]}
        built = {(item["stage"], item["source"]): item for item in manifest["artifacts"]}
        self.assertEqual(locked.keys(), built.keys())
        for key, item in locked.items():
            self.assertEqual(sha256(REPOSITORY / item["source"]), item["source_sha256"])
            for field in ("source_sha256", "microcode_bytes", "microcode_sha256", "dump_sha256"):
                self.assertEqual(item[field], built[key][field])

        for program in configuration["programs"]:
            self.assertIn(f'"{program["name"]}"', registry)
            for permutation in program["openmw_permutations"]:
                self.assertIn(permutation, registry)

        self.assertTrue(configuration["fail_closed"]["unknown_permutation"])
        self.assertFalse(configuration["distribution_policy"]["tracked_microcode"])
        self.assertFalse(configuration["distribution_policy"]["runtime_glsl_compiler"])

        runtime = report["runtime_result"]
        reflection = lock["runtime_reflection_totals"]
        self.assertEqual(report["pack"]["programs"], len(configuration["programs"]))
        self.assertEqual(report["pack"]["unique_artifacts"], len(lock["artifacts"]))
        self.assertEqual(report["pack"]["embedded_container_bytes"], lock["embedded_artifact_bytes"])
        self.assertEqual(report["pack"]["manifest"]["sha256"], sha256(REPOSITORY / report["pack"]["manifest"]["path"]))
        self.assertEqual(runtime["artifact_fnv1a64"], lock["embedded_artifact_fnv1a64"])
        self.assertEqual(runtime["vertex_ucode_bytes_across_programs"], reflection["vertex_ucode_bytes"])
        self.assertEqual(runtime["fragment_ucode_bytes_across_programs"], reflection["fragment_ucode_bytes"])
        self.assertEqual(runtime["vertex_constants_across_programs"], reflection["vertex_constants"])
        self.assertEqual(runtime["fragment_constants_across_programs"], reflection["fragment_constants"])
        self.assertEqual(runtime["vertex_attributes_across_programs"], reflection["vertex_attributes"])
        self.assertEqual(runtime["fragment_samplers_across_programs"], reflection["fragment_samplers"])

    def test_generated_microcode_is_not_tracked(self) -> None:
        completed = subprocess.run(
            ["git", "-C", str(REPOSITORY), "ls-files", "-z"],
            check=True,
            stdout=subprocess.PIPE,
        )
        tracked = {path.decode("utf-8") for path in completed.stdout.split(b"\0") if path}
        self.assertFalse(any(path.endswith((".vpo", ".fpo")) for path in tracked))


if __name__ == "__main__":
    unittest.main()
