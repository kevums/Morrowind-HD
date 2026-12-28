import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'tools'))
from controller_chord_wp1384 import apply_chord, validate_chord


class Pad:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        return lambda **kw: self.calls.append((name, kw))


class ChordTests(unittest.TestCase):
    def command(self):
        return dict(kind='stick_button', axes=[0,0,12000,0], button='start',
                    lead_ms=1500, duration_ms=3000)

    def test_stick_before_button_and_neutral_after(self):
        pad, waits = Pad(), []
        phases = apply_chord(pad, {'start':9}, self.command(), waits.append,
                             lambda:False, lambda:1)
        self.assertEqual([x[0] for x in pad.calls],
            ['left_joystick','right_joystick','update','press_button','update','reset','update'])
        self.assertEqual(waits, [1500,1500])
        self.assertEqual([p['phase'] for p in phases], ['stick','button_with_stick','neutral'])

    def test_stop_prevents_button_and_neutralizes(self):
        pad = Pad()
        apply_chord(pad, {'start':9}, self.command(), lambda ms:None, lambda:True, lambda:1)
        self.assertNotIn('press_button', [x[0] for x in pad.calls])
        self.assertEqual([x[0] for x in pad.calls][-2:], ['reset','update'])

    def test_exception_neutralizes(self):
        pad = Pad()
        def fail(ms):
            raise RuntimeError('wait failed')
        with self.assertRaises(RuntimeError):
            apply_chord(pad, {'start':9}, self.command(), fail, lambda:False, lambda:1)
        self.assertEqual([x[0] for x in pad.calls][-2:], ['reset','update'])

    def test_invalid_bounds_rejected(self):
        for change in [dict(duration_ms=3001),dict(lead_ms=3000),dict(lead_ms=49),
                       dict(axes=[0,0,32768,0]),dict(axes=[0,0,False,0]),
                       dict(axes=[0,0,0,0]),dict(button='unknown')]:
            with self.subTest(change=change), self.assertRaises(AssertionError):
                validate_chord(self.command() | change)


if __name__ == '__main__':
    unittest.main()
