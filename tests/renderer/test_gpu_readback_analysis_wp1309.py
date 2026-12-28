import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from analyze_gpu_readback_wp1309 import MODES, PIXELS, inspect


class DifferentialEvidence(unittest.TestCase):
    def fixture(self):
        header = ("OPENMW_PS3_WP1309_TRANSFER_BEGIN schema=1 width=1280 height=720 src_pitch=7680 "
                  "dst_pitch=7808 rows_per_band=134 rounds=8 modes=7 source=gpu_scissored_clear "
                  "format=x8r8g8b8 buffers=2 changing_seed=1 rgb_only=1")
        rows = []
        for index, name in enumerate(MODES):
            failing = index not in (3, 4)
            rows.append(dict(schema="1", mode=name, checked=str(PIXELS), mismatches=str(int(failing)),
                             failed_bands=str(int(failing)), passed=str(int(not failing)),
                             raw_recheck_checked=str(PIXELS if index == 6 else 0), raw_recheck_mismatches="0"))
        text = header + "\n" + "\n".join("OPENMW_PS3_WP1309_TRANSFER_MODE " + " ".join(
            f"{k}={v}" for k, v in row.items()) for row in rows)
        text += "\nOPENMW_PS3_WP1309_TRANSFER_DONE schema=1 modes=7 failed_modes=5 complete=1\n"
        runtime = dict(complete=True, timed_out=False, original_files_restored=True,
                       guest_exited_zero=True, static_decoder_observed=True, faults=[], modes=rows)
        return text, runtime

    def test_complete_differential(self):
        self.assertTrue(inspect(*self.fixture())["passed"])

    def test_clean_images_do_not_prove_a_reproduced_failure(self):
        text, runtime = self.fixture()
        text = text.replace("mismatches=1 failed_bands=1 passed=0", "mismatches=0 failed_bands=0 passed=1")
        self.assertFalse(inspect(text, runtime)["checks"]["image_paths_reproduce_corruption"])

    def test_missing_same_source_recheck_fails(self):
        text, runtime = self.fixture()
        text = text.replace(f"raw_recheck_checked={PIXELS}", "raw_recheck_checked=0")
        self.assertFalse(inspect(text, runtime)["checks"]["same_source_raw_recheck_matches"])

    def test_runtime_must_match_the_trace(self):
        text, runtime = self.fixture()
        runtime = copy.deepcopy(runtime)
        runtime["modes"][0]["mismatches"] = "0"
        self.assertFalse(inspect(text, runtime)["passed"])

    def test_short_pixel_count_fails(self):
        text, runtime = self.fixture()
        text = text.replace(f"checked={PIXELS}", "checked=1", 1)
        self.assertFalse(inspect(text, runtime)["checks"]["counts_and_flags_consistent"])

    def test_timeout_or_unrestored_run_fails(self):
        for key, value in (("timed_out", True), ("original_files_restored", False), ("guest_exited_zero", False)):
            text, runtime = self.fixture()
            runtime[key] = value
            self.assertFalse(inspect(text, runtime)["passed"])


if __name__ == "__main__":
    unittest.main()
