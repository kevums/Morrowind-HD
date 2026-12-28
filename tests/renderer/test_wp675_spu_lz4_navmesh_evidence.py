from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/renderer/wp675-spu-lz4-navmesh.json"


class Wp675SpuLz4NavmeshEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.runtime = (
            ROOT / "platform/ps3/spu/SpuLz4Runtime.cpp"
        ).read_text(encoding="utf-8")
        cls.worker = (
            ROOT / "platform/ps3/spu/SpuLz4Worker.c"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp675-spu-lz4-navmesh.patch"
        ).read_text(encoding="utf-8")
        cls.bootstrap = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")

    def test_workload_is_one_persistent_bounded_spu(self) -> None:
        workload = self.evidence["workload"]
        bounds = self.evidence["bounds"]
        self.assertEqual(workload["operation"], "raw_lz4_decompression")
        self.assertTrue(workload["persistent_worker"])
        self.assertEqual(workload["worker_spus"], 1)
        self.assertEqual(
            workload["worker_spus"] + workload["gem_requested_spus"],
            workload["usable_spus"],
        )
        self.assertEqual(bounds["maximum_input_bytes"], 48 * 1024)
        self.assertEqual(bounds["maximum_output_bytes"], 96 * 1024)
        self.assertLess(bounds["spu_size_section_total_bytes"], bounds["spu_local_store_bytes"])
        self.assertIn("spu_read_signal1", self.worker)
        self.assertIn("sysSpuThreadGroupStart", self.runtime)

    def test_openmw_consumer_keeps_original_ppu_fallback(self) -> None:
        fallback = self.evidence["fallback"]
        self.assertEqual(fallback["implementation"], "LZ4_decompress_safe")
        self.assertTrue(fallback["unchanged_openmw_size_check"])
        self.assertIn("trySpuLz4Decompress", self.overlay)
        self.assertIn("recordSpuLz4PpuFallback", self.overlay)
        self.assertIn("LZ4_decompress_safe", self.overlay)
        self.assertIn("OPENMW_PS3_SPU_LZ4_END", self.bootstrap)

    def test_cell_and_rpcs3_prove_the_worker_protocol(self) -> None:
        cell = self.evidence["verification"]["cell_gcc13"]
        self.assertTrue(cell["spu_worker_linked"])
        self.assertTrue(cell["full_openmw_linked"])
        self.assertEqual(cell["full_openmw_single_toc_margin_bytes"], 13_992)
        result = self.evidence["rpcs3"]["runtime_result"]
        self.assertTrue(result["passed"])
        self.assertEqual(result["worker_starts"], 1)
        self.assertEqual(result["worker_stops"], 1)
        self.assertEqual(result["completed"], 64)
        self.assertEqual(result["output_bytes"], 2 * 1024 * 1024)
        self.assertEqual(result["timeouts"], 0)
        self.assertEqual(result["protocol_failures"], 0)

    def test_emulator_result_is_not_physical_evidence(self) -> None:
        self.assertFalse(self.evidence["workload"]["physical_concurrent_coexistence_tested"])
        claims = self.evidence["claims_not_made"]
        self.assertIn("physical GEM and LZ4 worker coexistence passed", claims)
        self.assertIn("physical navmesh-cache performance improved", claims)
        self.assertFalse(
            self.evidence["current_hardware_checkpoint"]["wp675_game_package_created"]
        )

    def test_wp660_hardware_checkpoint_is_unchanged(self) -> None:
        checkpoint = self.evidence["current_hardware_checkpoint"]
        package = ROOT / checkpoint["package"]
        self.assertEqual(package.stat().st_size, checkpoint["bytes"])
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            checkpoint["sha256"],
        )
        self.assertIn("wp530_startup_trace", checkpoint["required_handoff_trace"])

    def test_source_identity_matches_the_implementation_commit(self) -> None:
        snapshot = self.evidence["source_snapshot"]
        for certificate in snapshot["files"].values():
            source = subprocess.check_output(
                ["git", "show", f"{snapshot['commit']}:{certificate['path']}"],
                cwd=ROOT,
            )
            self.assertEqual(len(source), certificate["bytes"])
            self.assertEqual(
                hashlib.sha256(source).hexdigest(), certificate["sha256"]
            )


if __name__ == "__main__":
    unittest.main()
