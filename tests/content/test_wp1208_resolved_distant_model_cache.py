import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_SHA256 = "4cc12b38e1c0ad1c32c220e88d45f91e89222d35afdbac311b77e120790f9a53"
EBOOT_SHA256 = "7f0f1469ee2f436c29da473d4cfd39f7f8cb68b6228f485f8186ac80122f37fb"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class ResolvedDistantModelCacheContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT
            / "overlays/openmw-0.51.0/wp1208-ps3-resolved-distant-model-cache.patch"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1208-resolved-distant-model-cache.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1208-resolved-distant-model-cache-rpcs3-0001/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1208-resolved-distant-model-cache-hardware-save-safe"
        )

    def test_cache_key_preserves_resolution_inputs(self) -> None:
        self.assertIn(
            "std::tuple<ESM::RefId, std::int32_t, unsigned char>", self.patch
        )
        self.assertIn("ref.mRefId, refNum.mContentFile, lod", self.patch)
        self.assertIn("worldspace_refid_content_file_lod", self.patch)

    def test_hit_skips_store_path_and_lod_resolution(self) -> None:
        lookup = self.patch.index("mPs3ResolvedModelCache.find(key)")
        store = self.patch.index("store.findStatic(ref.mRefId)", lookup)
        lod = self.patch.index("getLODMeshName(", store)
        insert = self.patch.index("mPs3ResolvedModelCache.emplace(key, model)", lod)
        self.assertLess(lookup, store)
        self.assertLess(store, lod)
        self.assertLess(lod, insert)
        self.assertIn("negative_entries=1", self.patch)

    def test_scope_and_runtime_accounting_are_explicit(self) -> None:
        self.assertIn("if (!activeGrid)", self.patch)
        self.assertIn("active_grid_unchanged=1", self.patch)
        self.assertIn("candidate_set=unchanged", self.patch)
        self.assertIn("OPENMW_PS3_WP1208_MODEL_CACHE_CHUNK", self.patch)
        self.assertIn("request_accounting", self.patch)

    def test_runtime_reuses_paths_without_losing_coverage(self) -> None:
        self.assertTrue(self.runtime["passed"])
        self.assertTrue(self.runtime["resolved_model_cache_gate_passed"])
        self.assertEqual(self.runtime["resolved_model_cache_runtime_markers"], 8)
        self.assertEqual(self.runtime["resolved_model_cache_total_requests"], 238)
        self.assertEqual(self.runtime["resolved_model_cache_total_hits"], 185)
        self.assertEqual(self.runtime["resolved_model_cache_total_misses"], 53)
        self.assertAlmostEqual(
            self.runtime["resolved_model_cache_hit_rate"], 185 / 238
        )
        self.assertEqual(self.runtime["resolved_model_cache_maximum_entries"], 53)
        self.assertTrue(
            self.runtime["resolved_model_cache_request_accounting_passed"]
        )
        self.assertTrue(
            self.runtime["resolved_model_cache_candidate_coverage_unchanged"]
        )
        self.assertEqual(self.runtime["total_object_instances_accepted"], 108)
        self.assertEqual(self.runtime["stereo_fixed_ui_left_draws"], 2618)
        self.assertEqual(self.runtime["stereo_fixed_ui_right_draws"], 2618)
        self.assertGreaterEqual(self.runtime["minimum_available_bytes"], 12582912)

    def test_report_does_not_overclaim_rpcs3_timing(self) -> None:
        timing = self.report["timing_observation"]
        self.assertFalse(timing["measurable_improvement_claimed"])
        self.assertFalse(
            self.report["physical_acceptance"]["performance_improvement_claimed"]
        )
        self.assertIn("effectively unchanged", timing["interpretation"])

    def test_save_safe_frame_packed_package_is_verified(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, 26505648)
        self.assertEqual(sha256_file(package_path), PACKAGE_SHA256)
        self.assertEqual(package["version"], "02.21")
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        stage = self.stage_root / "stage"
        self.assertEqual(sha256_file(stage / "USRDIR/EBOOT.BIN"), EBOOT_SHA256)
        self.assertTrue(
            (stage / "USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled")
            .is_file()
        )
        self.assertFalse(
            (stage / "USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
            .exists()
        )
        self.assertEqual(list(stage.rglob("*.omwsave")), [])
        blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
        self.assertFalse(
            any(
                path.suffix.casefold() in blocked
                for path in stage.rglob("*")
                if path.is_file()
            )
        )


if __name__ == "__main__":
    unittest.main()
