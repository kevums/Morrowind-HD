from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prepare_rpcs3_virtual_pad_profile import profile_for_user_index


class VirtualPadProfile(unittest.TestCase):
    def setUp(self):
        self.source = (b'Player 1 Input:\r\n  Handler: XInput\r\n  Device: "XInput Pad #1"\r\n'
                       b'  Config:\r\n    Cross: A\r\nPlayer 2 Input:\r\n  Handler: XInput\r\n'
                       b'  Device: "XInput Pad #1"\r\n')

    def test_only_player_one_device_changes(self):
        for index in range(4):
            self.assertEqual(profile_for_user_index(self.source, index), self.source.replace(
                b'"XInput Pad #1"', f'"XInput Pad #{index + 1}"'.encode(), 1))

    def test_reject_bad_index_or_ambiguous_profile(self):
        for index in (-1, 4):
            with self.assertRaises(ValueError):
                profile_for_user_index(self.source, index)
        for text in (b'', self.source + self.source, self.source.replace(b'Handler: XInput', b'Handler: Keyboard', 1),
                     self.source.replace(b'Device: "XInput Pad #1"', b'Device: "Null"', 1)):
            with self.assertRaises(ValueError):
                profile_for_user_index(text, 1)


if __name__ == "__main__":
    unittest.main()
