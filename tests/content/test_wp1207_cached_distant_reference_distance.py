import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_SHA256 = "7aeb117cdb1cab3aed18bc5ecd1f1b913d2483924a6649246f16e3cdb7fb25a7"
EBOOT_SHA256 = "3ba51f9f99f668dd0d93b3865d34c67adc649ba445c3fc4bbe22ccfe345f8814"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class CachedDistantReferenceDistanceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT
            / "overlays/openmw-0.51.0/wp1207-ps3-cached-distant-reference-distance.patch"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1207-cached-distant-reference-distance.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1207-cached-distant-reference-distance-rpcs3-0001/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1207-cached-distant-reference-distance-hardware-save-safe"
        )

    def test_distance_is_evaluated_once_when_a_reference_enters_the_heap(self) -> None:
        self.assertIn(
            "ref.mPs3DistanceSquared = (mViewPoint - ref.mPosition).length2();",
            self.patch,
        )
        self.assertIn("++mStats.mDistanceEvaluations;", self.patch)
        self.assertIn("one_per_collected", self.patch)

    def test_sort_filters_and_merge_reuse_the_cached_distance(self) -> None:
        for source in (
            "left.second.mPs3DistanceSquared",
            "right.second.mPs3DistanceSquared",
            "const RankedRef ranked(ref.mPs3DistanceSquared, refNum);",
            ": ref.mPs3DistanceSquared;",
            "< ref.mPs3DistanceSquared * minSizeMerged * minSizeMerged",
        ):
            self.assertIn(source, self.patch)

    def test_scope_and_coverage_invariants_are_explicit(self) -> None:
        self.assertIn("scope=distant_chunks", self.patch)
        self.assertIn("candidate_set=unchanged", self.patch)
        self.assertIn("active_grid_unchanged=1", self.patch)
        self.assertIn("#if defined(OPENMW_PS3_BOUNDED_OBJECT_PAGING)", self.patch)

    def test_runtime_executes_once_per_reference_without_losing_coverage(self) -> None:
        self.assertTrue(self.runtime["passed"])
        self.assertTrue(self.runtime["cached_distance_gate_passed"])
        self.assertEqual(self.runtime["cached_distance_runtime_markers"], 8)
        self.assertEqual(self.runtime["cached_distance_total_refs_collected"], 1518)
        self.assertEqual(self.runtime["cached_distance_total_evaluations"], 1518)
        self.assertTrue(
            self.runtime["cached_distance_one_evaluation_per_collected_ref"]
        )
        self.assertTrue(
            self.runtime["cached_distance_candidate_coverage_unchanged"]
        )
        self.assertEqual(self.runtime["cached_distance_total_refs_selected"], 352)
        self.assertEqual(self.runtime["cached_distance_total_refs_examined"], 238)
        self.assertEqual(self.runtime["total_object_instances_accepted"], 108)
        self.assertEqual(self.runtime["stereo_fixed_ui_left_draws"], 2681)
        self.assertEqual(self.runtime["stereo_fixed_ui_right_draws"], 2681)
        self.assertGreaterEqual(self.runtime["minimum_available_bytes"], 12582912)

    def test_save_safe_frame_packed_package_is_verified(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, 26504240)
        self.assertEqual(sha256_file(package_path), PACKAGE_SHA256)
        self.assertEqual(package["version"], "02.20")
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
