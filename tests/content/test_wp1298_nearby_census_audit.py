import importlib.util
from pathlib import Path
import unittest
import tempfile

SPEC = importlib.util.spec_from_file_location("nearby", Path(__file__).resolve().parents[2] / "tools/analyze_nearby_baseline_wp1297.py")
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)

PASS = "OPENMW_PS3_WP1298_RENDER_PASS schema=1 sample=1 frame=77 active=1 perspective=1 target=3 far=4096 terrain_base=2 terrain_blend=3 water=1 sky=1 other=2 emitted=10 submitted=9 skipped=1 finish_ok=1\n"
CAPTURE = "OPENMW_PS3_WP1298_NEARBY_READBACK schema=1 frame=77 main_terrain_frames=8 buffer=0 captured=1\n"


class CensusAudit(unittest.TestCase):
    def test_primary_scene_fbo_is_valid_in_schema_two(self):
        scene = PASS.replace("schema=1", "schema=2").replace("target=3", "target=0 camera_name=SceneCam main_scene=1")
        self.assertTrue(all(AUDIT.inspect_census(scene + CAPTURE)["checks"].values()))
        for wrong in (scene.replace("main_scene=1", "main_scene=0"),
                      scene.replace("SceneCam", "Reflection"), scene.replace("perspective=1", "perspective=0")):
            self.assertFalse(AUDIT.inspect_census(wrong + CAPTURE)["checks"]["exterior_capture_after_main_terrain"])

    def test_complete_pass_accounting_and_matching_capture(self):
        self.assertTrue(all(AUDIT.inspect_census(PASS + CAPTURE)["checks"].values()))

    def test_no_capture_or_wrong_frame_is_not_exterior_image(self):
        for text in (PASS, PASS + CAPTURE.replace("frame=77", "frame=78"), PASS + CAPTURE.replace("captured=1", "captured=0")):
            self.assertFalse(AUDIT.inspect_census(text)["checks"]["exterior_capture_after_main_terrain"])

    def test_orthographic_callback_does_not_validate_main_image(self):
        self.assertFalse(AUDIT.inspect_census(PASS.replace("perspective=1", "perspective=0") + CAPTURE)["checks"]["exterior_capture_after_main_terrain"])

    def test_offscreen_or_wrong_far_plane_does_not_validate_requested_view(self):
        self.assertFalse(AUDIT.inspect_census(PASS.replace("target=3", "target=0") + CAPTURE)["checks"]["exterior_capture_after_main_terrain"])
        self.assertFalse(AUDIT.inspect_census(PASS.replace("far=4096", "far=16384") + CAPTURE)["checks"]["main_camera_far_plane_matches_short_distance"])

    def test_missing_or_inconsistent_submissions_fail(self):
        self.assertFalse(AUDIT.inspect_census("")["checks"]["submission_categories_reconcile"])
        self.assertFalse(AUDIT.inspect_census(PASS.replace("water=1", "water=9"))["checks"]["submission_categories_reconcile"])

    def test_failed_callback_and_excess_logging_fail(self):
        self.assertFalse(AUDIT.inspect_census(PASS.replace("finish_ok=1", "finish_ok=0"))["checks"]["census_finish_succeeded"])
        self.assertFalse(AUDIT.inspect_census(PASS * 97)["checks"]["render_pass_census_present_and_bounded"])

    def test_truncated_callback_produces_failed_audit(self):
        result = AUDIT.inspect_census("OPENMW_PS3_WP1298_RENDER_PASS schema=1 sample=1 emitted=9\n")
        self.assertFalse(result["checks"]["submission_categories_reconcile"])
        self.assertFalse(result["checks"]["census_finish_succeeded"])

    def test_duplicate_sample_is_not_complete_sequence(self):
        self.assertFalse(AUDIT.inspect_census(PASS + PASS)["checks"]["census_sample_sequence_complete"])

    def test_late_image_requires_all_pixels_and_successful_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertFalse(any(AUDIT.inspect_late_readback(root)["checks"].values()))
            ppm = root / "openmw_ps3_wp1298_nearby_frame.ppm"
            ppm.write_bytes(b"P6\n1280 720\n255\n" + bytes(1280 * 720 * 3))
            marker = root / "openmw_ps3_wp1298_nearby_readback.txt"
            marker.write_text("OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured width=1280 height=720 image_written=1 passed=1\n")
            self.assertTrue(all(AUDIT.inspect_late_readback(root)["checks"].values()))
            ppm.write_bytes(ppm.read_bytes()[:-1])
            self.assertFalse(AUDIT.inspect_late_readback(root)["checks"]["late_frame_pixels_complete_720p"])


if __name__ == "__main__":
    unittest.main()
