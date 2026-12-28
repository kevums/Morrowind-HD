import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from assess_later_scene_wp1324 import TARGETS, verify_capture_join


class LaterCaptureJoin(unittest.TestCase):
    def test_frame_identity_and_original_window(self):
        early = json.loads((ROOT / 'reports/renderer/wp1323-untextured-street-comparison.json').read_bytes())['candidate_main_passes']
        last = int(early[-1]['frame'])
        passes, captures = [], []
        for ordinal, target in enumerate(TARGETS, 1):
            frame = str(last + target)
            p = dict(early[-1], sample=str(ordinal), frame=frame, osg_frame=frame, main_terrain_frames='16')
            c = dict(schema='1', ordinal=str(ordinal), frame=frame, early_main_frames='16',
                post_window_main_passes=str(target), captured='1', settled_claim='0')
            passes.append(p); captures.append(c)
        verify_capture_join(early, passes, captures)
        base = [early, passes, captures]
        cases = []
        def case():
            value = copy.deepcopy(base); cases.append(value); return value
        case()[0].pop()
        case()[1].pop()
        case()[2][0]['frame'] = str(last)
        case()[1][0]['osg_frame'] = str(last)
        case()[1][0]['main_scene'] = '0'
        case()[1][0]['finish_ok'] = '0'
        case()[1][0]['camera_name'] = 'Reflection'
        case()[2][0]['captured'] = '0'
        case()[2][0]['settled_claim'] = '1'
        case()[2][0]['post_window_main_passes'] = '31'
        value = case(); value[1][0]['terrain_base'] = '0'; value[1][0]['terrain_blend'] = '0'
        value = case(); value[1][1]['frame'] = value[1][1]['osg_frame'] = value[2][1]['frame'] = str(last + 33)
        for index, value in enumerate(cases):
            with self.subTest(index=index), self.assertRaises(ValueError):
                verify_capture_join(*value)


if __name__ == '__main__':
    unittest.main()
