"""Known CPU intervals and corrupted evidence for the viewer partition."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from viewer_partition_wp1351 import analyze_viewer


def fixture():
    lines = []
    for frame in range(1, 257):
        lines.extend([
            f'OPENMW_PS3_WP1335_ENGINE_PHASE sample={frame} frame={frame} end_frame={frame} rendering_us=100000',
            f'OPENMW_PS3_WP1336_RENDER_WORK sample={frame} frame={frame} world_callback_us=40000 ui_submit_us=5000 frame_begin_us=5000 frame_present_us=5000',
            f'OPENMW_PS3_WP1351_VIEWER_STATS schema=1 sample={frame} frame={frame} end_frame={frame} valid=1 cameras=1 capacity=8 overflow=0 single_threaded=1 threading_model=0 setup_us=12 read_restore_us=20 flags_restored=1',
            f'OPENMW_PS3_WP1351_CAMERA_STATS schema=1 sample={frame} frame={frame} camera=0 valid=1 collected_before=0 cull_begin_us=1000000 cull_end_us=1020000 cull_us=20000 draw_begin_us=1021000 draw_end_us=1081000 draw_us=60000'])
    cost = dict(excluded_frames=list(range(1, 7)), ordinary_frames=250,
        detailed_render_summary=dict(viewer_unattributed=dict(total_us=45000 * 250)))
    return '\n'.join(lines), cost


class Partition(unittest.TestCase):
    def test_known_intervals(self):
        text, cost = fixture(); result = analyze_viewer(text, cost)
        self.assertTrue(result['partition_passed'])
        self.assertEqual(result['summary']['cull']['median_us'], 20000)
        self.assertEqual(result['summary']['draw_outside_native_callbacks']['median_us'], 15000)
        self.assertEqual(result['summary']['viewer_outside_traversals_and_frame_lifecycle']['median_us'], 10000)
        self.assertEqual(result['viewer_remainder_total_us'], 45000 * 250)

    def test_corrupt_evidence_rejected(self):
        text, cost = fixture()
        for old, new in (
            ('single_threaded=1', 'single_threaded=0'),
            ('flags_restored=1', 'flags_restored=0'),
            ('draw_begin_us=1021000 draw_end_us=1081000', 'draw_begin_us=1010000 draw_end_us=1070000'),
            ('cull_us=20000', 'cull_us=nan'),
            ('world_callback_us=40000', 'world_callback_us=80000'),
            ('camera=0', 'camera=1')):
            with self.subTest(old=old), self.assertRaises(AssertionError):
                analyze_viewer(text.replace(old, new, 1), cost)


if __name__ == '__main__': unittest.main()
