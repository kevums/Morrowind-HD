import copy
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from rig_work_partition_wp1352 import validate_pair, PHASES, COUNTS


class PartitionTest(unittest.TestCase):
    def rows(self):
        common = dict(schema=1, sample=1, frame=12, end_frame=12, traversal=12, valid=1, active_scopes=0,
            cull_us=0, bounds_us=0, **{p + '_us': 0 for p in PHASES}, **{p: 0 for p in COUNTS})
        u = dict(common, window='update', bounds_calls=4, bounds_us=80)
        r = dict(common, window='render', cull_calls=3, updated=2, cached=1, bones=8,
            groups=4, vertices=16, normals=16, tangents=8, cull_us=70,
            prelude_us=1, bones_us=2, matrices_us=3, skin_us=50, dirty_us=4, apply_us=9, cleanup_us=1)
        e = dict(sample='1', frame='12', end_frame='12', update_us='100', rendering_us='300')
        return u, r, e

    def test_known_partition(self):
        p = validate_pair(*self.rows(), 110)
        self.assertEqual(p['other_cull_us'], 40)
        self.assertEqual(p['skin_us'], 50)
        self.assertEqual(p['bounds_us'], 80)

    def test_corruptions(self):
        for window, key, value in [(0, 'bounds_us', 101), (0, 'cull_calls', 1), (1, 'valid', 0),
            (1, 'traversal', 11), (1, 'active_scopes', 1), (1, 'skin_us', 49),
            (1, 'normals', 17), (1, 'failed', 1), (1, 'cached', 2), (1, 'bounds_calls', 1)]:
            with self.subTest(key=key):
                rows = copy.deepcopy(self.rows()); rows[window][key] = value
                with self.assertRaises(AssertionError): validate_pair(*rows, 110)
        with self.assertRaises(AssertionError): validate_pair(*self.rows(), 69)


if __name__ == '__main__': unittest.main()
