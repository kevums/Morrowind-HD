from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp525-compact-ppu-image.json"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp525-size-optimized-ppu-image.patch"
ADR = ROOT / "docs" / "adr" / "0059-compact-ppu-application-image.md"
HARDWARE = ROOT / "docs" / "wp525-hardware-game-shell-entry-check.md"
RUNTIME_ROOT = ROOT / "reports" / "runtime"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class Wp525CompactPpuImageEvidenceTest(unittest.TestCase):
    def test_wp525_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        overlay = OVERLAY.read_text(encoding="utf-8")
        adr = ADR.read_text(encoding="utf-8")
        hardware = HARDWARE.read_text(encoding="utf-8")

        self.assertEqual(evidence["work_package"], "WP-525")
        policy = evidence["overlay"]
        self.assertEqual(sha256(OVERLAY), policy["sha256"])
        self.assertEqual(policy["optimization_level"], "O2")
        self.assertFalse(policy["os_enabled"])
        self.assertFalse(policy["feature_pruning"])
        self.assertNotIn("-Os", policy["compile_options"])
        for token in (
            "OPENMW_PS3_SIZE_OPTIMIZED_IMAGE",
            "OPENMW_PS3_NATIVE_RSX_DEPENDENCY_AUDIT",
            "target_compile_options(openmw-lib",
            "target_compile_options(openmw PRIVATE",
            "target_compile_options(components",
            "--param=inline-unit-growth=5",
        ):
            self.assertIn(token, overlay)

        baseline = evidence["baseline_v071"]
        final = evidence["compact_inline_v073"]
        reductions = evidence["reductions_from_v071"]
        self.assertEqual(
            baseline["loadable_text_bytes"] - final["loadable"]["text_bytes"],
            reductions["loadable_text_bytes"],
        )
        self.assertEqual(
            baseline["elf_text_section_bytes"] - final["elf_text_section_bytes"],
            reductions["elf_text_section_bytes"],
        )
        self.assertEqual(
            baseline["finalized_package"]["bytes"]
            - final["rolling_package"]["finalized_package"]["bytes"],
            reductions["finalized_package_bytes"],
        )
        self.assertEqual(
            final["debug_elf"]["sha256"], final["debug_elf"]["noop_rebuild_sha256"]
        )
        self.assertEqual(final["archives"]["openmw_lib"]["members"], 369)
        self.assertEqual(final["archives"]["components"]["members"], 444)
        for symbol in (
            "OpenMWPS3::GameShell::begin()",
            "OpenMWPS3::Input::updateOpenMwArcDash(float, bool)",
            "MWPhysics::PhysicsSystem::castActorShape(MWWorld::ConstPtr const&, osg::Vec3f const&, osg::Vec3f const&, int) const",
            "MWPhysics::PhysicsSystem::isActorShapeClear(MWWorld::ConstPtr const&, osg::Vec3f const&, int) const",
            "MWWorld::World::queueMovement(MWWorld::Ptr const&, osg::Vec3f const&)",
        ):
            self.assertIn(symbol, final["linked_symbols"])

        controlled = evidence["rpcs3_0030_controlled"]
        self.assertEqual(controlled["version"], "0.0.30-16148-f64d6bc6 Alpha | master")
        settled = controlled["v073_settled_cache"]
        self.assertEqual(settled["modules_compiled"], 0)
        self.assertTrue(settled["jit_out_of_memory"])
        self.assertEqual(settled["jit_allocation_size"], "0xd1ff0")
        self.assertFalse(settled["loader_boundary_observed"])
        static = controlled["v073_static"]
        self.assertTrue(static["loader_boundary_observed"])
        self.assertFalse(static["marker_observed"])
        self.assertTrue(static["timed_out"])
        self.assertEqual(static["fatal_lines"], 0)

        cross = evidence["rpcs3_0042_cross_version"]
        self.assertIn("not a size-only comparison", cross["classification"])
        self.assertTrue(cross["v073_warm"]["loader_boundary_observed"])
        self.assertFalse(cross["v073_warm"]["jit_out_of_memory"])
        self.assertFalse(cross["v073_warm"]["marker_observed"])

        for directory, hashes in evidence["runtime_evidence_sha256"].items():
            runtime_dir = RUNTIME_ROOT / directory
            for name, expected in hashes.items():
                hash_fn = sha256_lf if name in {"result.json", "result.txt"} else sha256
                self.assertEqual(hash_fn(runtime_dir / name), expected)

        old_warm_log = (
            RUNTIME_ROOT / "wp525-compact-o2-llvm-warm-strict" / "RPCS3.log"
        ).read_text(encoding="utf-8")
        settled_log = (
            RUNTIME_ROOT
            / "wp525-compact-inline-rpcs3-0030-llvm-settled-strict"
            / "RPCS3.log"
        ).read_text(encoding="utf-8")
        static_log = (
            RUNTIME_ROOT
            / "wp525-compact-inline-rpcs3-0030-static-strict"
            / "RPCS3.log"
        ).read_text(encoding="utf-8")
        new_warm_log = (
            RUNTIME_ROOT / "wp525-compact-inline-llvm-warm-strict" / "RPCS3.log"
        ).read_text(encoding="utf-8")
        self.assertIn("RPCS3 v0.0.30-16148-f64d6bc6", old_warm_log)
        self.assertIn("JIT: Out of memory (size=0xcaef1, align=0x10)", old_warm_log)
        self.assertIn("JIT: Out of memory (size=0xd1ff0, align=0x10)", settled_log)
        self.assertIn("_sysProcessElf", static_log)
        self.assertNotIn("OPENMW_PS3_GAME_SHELL_BEGIN", static_log)
        self.assertIn("RPCS3 v0.0.42-19745-2dc6cf01", new_warm_log)
        self.assertIn("_sysProcessElf", new_warm_log)
        self.assertNotIn("JIT: Out of memory", new_warm_log)

        boundary = evidence["evidence_boundary"]
        self.assertFalse(boundary["rpcs3_0030_llvm_jit_limit_cleared"])
        for key in (
            "complete_shell_openmw_main_observed",
            "production_marker_observed",
            "live_game_shell_observed",
            "live_gameplay_observed",
            "physical_console_entry_proved",
            "physical_console_gameplay_proved",
        ):
            self.assertFalse(boundary[key])
        self.assertIn("cannot establish", adr)
        self.assertIn("code size alone", adr)
        self.assertIn("OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=1", hardware)


if __name__ == "__main__":
    unittest.main()
