"""Challenge the GPU/raw distinction using retained CLOSED observations."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from audit_color_visibility_wp1328 import check_rows, fields


class ColorVisibilityEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / 'reports/runtime/wp1328-color-framepacked-0002/TTY.log'
        if not path.exists():
            raise unittest.SkipTest('Requires CLOSED WP1328 frame-packed observations')
        cls.rows = fields(path.read_text(), 'COLOR_RESULT')

    def test_gpu_pass_and_raw_failure_remain_distinct(self):
        checked = check_rows(self.rows, 2, 2)
        self.assertTrue(all(r['gpu'] for r in checked))
        self.assertEqual(sum(not r['raw'] for r in checked), 12)
        self.assertEqual(sum(r['detected'] for r in checked), 2)

    def test_stale_gpu_color_cannot_claim_success(self):
        rows = copy.deepcopy(self.rows)
        row = next(r for r in rows if r['raw_passed'] == '0')
        row['gpu'] = row['raw']
        with self.assertRaises(AssertionError):
            check_rows(rows, 2, 2)

    def test_stale_raw_color_cannot_claim_success(self):
        rows = copy.deepcopy(self.rows)
        next(r for r in rows if r['raw_passed'] == '0')['raw_passed'] = '1'
        with self.assertRaises(AssertionError):
            check_rows(rows, 2, 2)

    def test_expected_colors_are_independent(self):
        rows = copy.deepcopy(self.rows)
        row = next(r for r in rows if r['raw_passed'] == '0')
        row.update(expected=row['raw'], gpu=row['raw'], raw_passed='1', after_passed='1')
        with self.assertRaises(AssertionError):
            check_rows(rows, 2, 2)

    def test_missing_eye_is_rejected(self):
        with self.assertRaises(AssertionError):
            check_rows([r for r in self.rows if r['eye'] == '0'], 2, 2)

    def test_quantization_tolerance_cannot_be_inflated(self):
        rows = copy.deepcopy(self.rows)
        next(r for r in rows if r['tolerance'] == '1')['tolerance'] = '100'
        with self.assertRaises(AssertionError):
            check_rows(rows, 2, 2)

    def test_depth_clear_negative_must_change_gpu_color(self):
        rows = copy.deepcopy(self.rows)
        next(r for r in rows if r['negative'] == '1')['gpu'] = 'ff33cc55,ff664466'
        with self.assertRaises(AssertionError):
            check_rows(rows, 2, 2)


if __name__ == '__main__':
    unittest.main()
