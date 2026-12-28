"""Mutation checks against retained CLOSED GPU observations, not generated masks."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from analyze_first_person_depth_oracle_wp1327 import audit_gpu_run, check_gpu_rows, check_negative, markers, read


class DepthOracleEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / 'reports/runtime/wp1327-depth-gpu-framepacked-0002/TTY.log'
        if not path.exists():
            raise unittest.SkipTest('Requires retained CLOSED WP1327 frame-packed evidence')
        tty = path.read_text()
        cls.rows = markers(tty, 'GPU_DEPTH_RESULT')
        cls.negatives = markers(tty, 'GPU_DEPTH_NEGATIVE')

    def test_retained_observations(self):
        check_gpu_rows(self.rows, 2)
        check_negative(self.negatives, 2)

    def test_self_reported_green_cannot_hide_cleared_main_depth(self):
        rows = copy.deepcopy(self.rows)
        row = next(r for r in rows if r['stage'] == 'after_ordinary' and r['plane'] == '0')
        row.update(expected='3', observed='3', passed='1', color='ff33cc55,ff33cc55')
        with self.assertRaises(AssertionError):
            check_gpu_rows(rows, 2)

    def test_retained_left_eye_is_required(self):
        rows = [r for r in self.rows if r['retained'] != '1']
        with self.assertRaises(AssertionError):
            check_gpu_rows(rows, 2)

    def test_depth_writes_in_the_oracle_are_rejected(self):
        rows = copy.deepcopy(self.rows)
        rows[0]['depth_write'] = '1'
        with self.assertRaises(AssertionError):
            check_gpu_rows(rows, 2)

    def test_unrecognized_color_is_not_a_depth_rejection(self):
        rows = copy.deepcopy(self.rows)
        row = next(r for r in rows if r['observed'] == '0')
        row['color'] = 'ff112233,ff020406'
        with self.assertRaises(AssertionError):
            check_gpu_rows(rows, 2)

    def test_negative_control_must_actually_change_pixels(self):
        rows = copy.deepcopy(self.negatives)
        rows[0]['color'] = 'ff020406,ff020406'
        with self.assertRaises(AssertionError):
            check_negative(rows, 2)

    def test_both_eyes_need_negative_controls(self):
        with self.assertRaises(AssertionError):
            check_negative(self.negatives[:1], 2)

    def test_current_restoration_failure_is_not_promoted(self):
        final = read(ROOT / 'artifacts/diagnostics/wp1327-readback-audit-v7/finalized-identity.json')
        evidence = audit_gpu_run('wp1327-depth-gpu-mono-0005', final)
        self.assertFalse(evidence['restored_binding_passed'])
        self.assertFalse(evidence['ordinary_colors_passed'])
        self.assertFalse(evidence['aggregate_gpu_passed'])
        self.assertFalse(evidence['combined_probe_passed'])


if __name__ == '__main__':
    unittest.main()
