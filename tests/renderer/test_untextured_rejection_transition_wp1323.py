import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from compare_untextured_street_wp1323 import verify_transition


class UntexturedTransition(unittest.TestCase):
    def test_real_closed_capture_and_invalid_transitions(self):
        report = json.loads((ROOT / 'reports/renderer/wp1323-untextured-street-comparison.json').read_bytes())
        base = [report['original_expected_rejections'], report['candidate_main_passes'],
            report['candidate_rejections'], report['untextured_submission_proof']]
        _, transitions = verify_transition(*base)
        self.assertEqual(len(transitions), 3)
        cases = []
        def case():
            value = copy.deepcopy(base); cases.append(value); return value
        case()[3].clear()
        case()[3][0]['sha'] = '0' * 64
        case()[3][0]['status'] = '10'
        case()[3][0]['resource_skips'] = '1'
        case()[3][0]['indices'] = '3'
        case()[3][0]['frame'] = '-1'
        case()[3][0]['name'] = 'unrelated'
        value = case(); value[3][1]['frame'] = value[3][0]['frame']
        value = case(); value[2][0]['count'] = '0'; value[1][0]['rejected'] = '1'
        case()[1][0]['rejected'] = '99'
        case()[0][-1]['13'] = 2
        value = case(); value[2].append(dict(value[2][0]))
        for index, value in enumerate(cases):
            with self.subTest(index=index), self.assertRaises(ValueError):
                verify_transition(*value)


if __name__ == '__main__':
    unittest.main()
